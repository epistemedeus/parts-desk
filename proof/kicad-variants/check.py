"""Compare fresh KiCad exports and optionally an importer's per-reference CSV."""
import argparse
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
SCH, PCB = "Shunt.kicad_sch", "Shunt.kicad_pcb"
INPUTS = [SCH, PCB, "Shunt.kicad_pro", "sym-lib-table", "fp-lib-table",
          "ShuntParts.kicad_sym", "ShuntParts.pretty/R_0805.kicad_mod"]
BUILDS = ("Base", "Trim", "Bench")
BOM = ["sch", "export", "bom", "--fields", "Reference,Value,DNP,EXCLUDE_FROM_BOARD",
       "--labels", "Ref,Value,DNP,NoBoard", "--sort-field", "Reference"]
POS = ["pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both"]
JOBS = {"bom": BOM, "bom_no_dnp": BOM + ["--exclude-dnp"],
        "pos": POS, "pos_no_dnp": POS + ["--exclude-dnp"]}
COLUMNS = "build ref bom bom_value dnp exclude_board bom_no_dnp pos pos_value pos_no_dnp pos_no_dnp_value".split()


def cli(directory, *args):
    result = subprocess.run(["kicad-cli", *args], cwd=directory, check=True,
                            env=dict(os.environ, LC_ALL="C"), stdout=subprocess.PIPE,
                            text=True, timeout=60)
    return result.stdout.strip()


def project(work):
    for name in INPUTS:
        (work / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, work / name)
    settings = json.loads((work / "Shunt.kicad_pro").read_text(encoding="utf8"))
    names = [item["name"] for item in settings["schematic"]["variants"]]
    if sorted(names) != sorted(BUILDS[1:]):
        raise ValueError(f"unexpected project variants {names}")


def checks(work):
    for command, source in [(["sch", "erc"], SCH), (["pcb", "drc", "--schematic-parity"], PCB)]:
        report = work / (command[1] + ".txt")
        try:
            cli(work, *command, "--exit-code-violations", "-o", report.name, source)
        except subprocess.CalledProcessError:
            if report.exists():
                print(report.read_text(encoding="utf8"), file=sys.stderr)
            raise
    # A PCB-only hand-fit flag would still give the right positions.
    cli(work, "sch", "export", "netlist", "--format", "kicadxml", "-o", "probe.xml", SCH)
    xml = ET.parse(work / "probe.xml")
    path = "./components/comp[@ref='R4']/variants/variant[@name='Bench']"
    if xml.find(path + "/property[@name='exclude_from_pos_files'][@value='1']") is None:
        raise ValueError("Bench R4 missing position exclusion in schematic netlist metadata")


def exports(work):
    for build in BUILDS:
        variant = [] if build == "Base" else ["--variant", build]
        for job, args in JOBS.items():
            cli(work, *args, *variant, "-o", f"{build}.{job}.csv",
                SCH if args[0] == "sch" else PCB)


def read(path, columns, keys):
    result = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, strict=True)
        if next(rows, None) != columns:
            raise ValueError(f"{path.name} expected columns {columns}")
        for line, fields in enumerate(rows, 2):
            key = tuple(fields[:keys])
            if len(fields) != len(columns) or not all(key) or key in result:
                raise ValueError(f"{path.name} line {line} invalid or duplicate key {key}")
            result[key] = dict(zip(columns[keys:], fields[keys:]))
    return result


def compare(label, expected, actual):
    errors = []
    for key in sorted(expected.keys() | actual.keys()):
        tag = label + " " + " ".join(key)
        if key not in actual or key not in expected:
            errors.append(tag + (" missing" if key not in actual else " unexpected"))
            continue
        for field, value in expected[key].items():
            got = actual[key][field]
            if value != got:
                errors.append(f"{tag} {field} expected {value!r}, got {got!r}")
    if errors:
        raise ValueError("\n".join(errors))


def load(directory):
    data = {}
    for build in BUILDS:
        for job in JOBS:
            header = ("Ref Value DNP NoBoard" if job.startswith("bom") else
                      "Ref Val Package PosX PosY Rot Side")
            name = f"{build}.{job}.csv"
            data[build, job] = read(directory / name, header.split(), 1)
    return data


def matrix(data):
    # Join the four observed sets. No rule here decides which parts to output.
    result = {}
    for build in BUILDS:
        bom, buy = data[build, "bom"], data[build, "bom_no_dnp"]
        pos, place = data[build, "pos"], data[build, "pos_no_dnp"]
        for key in sorted(bom.keys() | buy.keys() | pos.keys() | place.keys()):
            b = bom.get(key, {})
            flags = {"": "0", "DNP": "1", "Excluded from board": "1", None: "-"}
            values = [int(key in bom), b.get("Value", "-"), flags[b.get("DNP")],
                      flags[b.get("NoBoard")], int(key in buy), int(key in pos),
                      pos.get(key, {}).get("Val", "-"), int(key in place),
                      place.get(key, {}).get("Val", "-")]
            result[build, key[0]] = dict(zip(COLUMNS[2:], map(str, values)))
    return result


def negative_control(joined):
    # Same reference, same membership, wrong part. Leave all files intact.
    stale = joined.copy()
    stale["Trim", "R1"] = joined["Base", "R1"]
    try:
        compare("control", joined, stale)
    except ValueError as exc:
        if "Trim R1 bom_value" in str(exc) and "Trim R1 pos_no_dnp_value" in str(exc):
            return
        raise
    raise ValueError("accepted the base part for Trim R1")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?", help="same columns as matrix.csv")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        project(work)
        version = cli(work, "version")
        if not version.startswith("10."):
            raise ValueError(f"expected KiCad 10, found {version}")
        print("KiCad", version)
        checks(work)
        exports(work)
        fresh = load(work)
    for key, expected in load(ROOT / "golden").items():
        compare(" ".join(key), expected, fresh[key])
    joined = matrix(fresh)
    compare("matrix", read(ROOT / "matrix.csv", COLUMNS, 2), joined)
    negative_control(joined)
    if args.candidate:
        compare("candidate", joined, read(args.candidate, COLUMNS, 2))
    print(f"PASS   ERC, DRC with parity, 12 native CSVs, {len(joined)} build/reference pairs")
    print("PASS   Rejected base R1 in Trim with unchanged row counts")
    if args.candidate:
        print("PASS   Candidate matches KiCad")


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError, csv.Error, ET.ParseError, subprocess.SubprocessError) as exc:
        sys.exit(f"FAIL: {exc}")
