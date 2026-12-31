#!/usr/bin/env python3
"""Compare the assembly choices in two unpacked KiCad 10 projects offline."""
import argparse
import csv
from decimal import Decimal
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

BOM = "Ref Value Footprint Qty DNP NoBoard MPN Manufacturer Supplier Unit Build".split()
POS = "Ref Val Package PosX PosY Rot Side".split()
FIELDS = ("Reference,Value,Footprint,QUANTITY,DNP,EXCLUDE_FROM_BOARD,"
          "MPN,Manufacturer,Supplier,Unit,${VARIANT}")
JOBS = ("BOM", "BOM*", "POS", "POS*")
FLAGS = {"exclude_from_pos_files": "NoPos", "exclude_from_bom": "NoBOM", "dnp": "DNP"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def title(name):
    return json.dumps(name, ensure_ascii=False) if name else "Default"


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate key {key!r}")
        result[key] = value
    return result


def tokens(path):
    return iter(re.findall(r'"(?:[^"\\]|\\.)*"|[()]|[^()\s"]+', path.read_text(encoding="utf-8-sig")))


def children(path):
    """Locate direct sheet links only."""
    stream = tokens(path)
    stack, links, sheets = [], [], 0
    for token in stream:
        if token == "(":
            kind = next(stream, "")
            if kind == "sheet":
                sheets += 1
            if kind == "property" and stack[-1:] == ["sheet"]:
                key = next(stream, "").lower()
                if key == '"sheetfile"':
                    raw = next(stream, "")
                    require(re.fullmatch(r'"[^"\\/:$]+\.kicad_sch"', raw),
                            f"{path.name} needs a sibling sheet with a literal file name")
                    links.append(raw[1:-1])
            stack.append(kind)
        elif token == ")":
            require(stack, f"unbalanced {path.name}")
            stack.pop()
    require(not stack and sheets == len(links), f"check sheet links in {path.name}")
    return links


def stage(source, work):
    source = Path(source).absolute()
    require(source.suffix == ".kicad_pro" and source.stem, "choose an unpacked .kicad_pro")
    work.mkdir()

    def copy(path):
        require(path.is_file() and not path.is_symlink() and path.stat().st_size,
                f"need a nonempty regular file {path.name!r}")
        dest = work / path.name
        shutil.copyfile(path, dest)
        return dest

    project = copy(source)
    doc = json.loads(project.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    require(isinstance(doc, dict) and isinstance(doc.get("schematic"), dict),
            "missing schematic settings")
    sch = doc["schematic"]
    entries = sch.get("variants")
    require(isinstance(entries, list), "need schematic.variants as an explicit list")
    names = []
    for entry in entries:
        name = entry.get("name") if isinstance(entry, dict) else None
        require(isinstance(name, str) and name.strip() and name == name.strip()
                and name.isprintable() and not name.startswith("-"), "invalid build name")
        names.append(name)
    require(len({name.casefold() for name in names}) == len(names), "duplicate build name")
    root = source.with_suffix(".kicad_sch")
    tops = sch.get("top_level_sheets", [])
    if tops != []:
        require(isinstance(tops, list) and len(tops) == 1 and isinstance(tops[0], dict)
                and tops[0].get("filename") == root.name, "need one same-stem root schematic")
    copy(source.with_suffix(".kicad_pcb"))
    done = set()

    def visit(path, parents):
        require(path not in parents, "circular sheet link")
        if path not in done:
            for child in children(copy(path)):
                visit(source.parent / child, parents | {path})
            done.add(path)

    visit(root, set())
    return project, sorted(names)


def reference(ref, rows):
    require(ref and ref.isprintable() and not re.search(r"[\s,?]", ref) and ref not in rows,
            f"missing, grouped, unannotated or duplicate reference {ref!r}")


def read_csv(path, bom, name):
    rows = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f, strict=True)
        columns = BOM if bom else POS
        require(next(reader, None) == columns, "missing or unexpected CSV header")
        for items in reader:
            require(len(items) == len(columns), f"malformed CSV line {reader.line_num}")
            row = dict(zip(columns, items))
            ref = row.pop("Ref")
            reference(ref, rows)
            if bom:
                require(row.pop("Build") == name, f"{ref} KiCad selected a different build")
                require(row["Qty"] == "1" and row["DNP"] in ("", "DNP") and
                        row["NoBoard"] in ("", "Excluded from board"), f"{ref} check Qty or flags")
            else:
                row["Value"] = row.pop("Val")
                require(row["Side"] in ("top", "bottom"), f"{ref} invalid Side")
                for field in ("PosX", "PosY", "Rot"):
                    require(re.fullmatch(r"-?\d+(?:\.\d+)?", row[field]), f"{ref} invalid {field}")
                    row[field] = Decimal(row[field])
            require(row["Value"].strip(), f"{ref} empty Value")
            rows[ref] = row
    return rows


def placed_symbols(path):
    """Read only top-level symbol instances. Ignore library definitions."""
    stack = []
    for token in tokens(path):
        if token == "(":
            stack.append([])
        elif token == ")":
            node = stack.pop()
            if len(stack) == 1 and node[:1] == ["symbol"]:
                yield node
            elif len(stack) > 1 and stack[1][:1] == ["symbol"]:
                stack[-1].append(node)
        elif stack:
            stack[-1].append(token)


def unit_flags(project, names, result, multiple):
    """XML has one property set per component, even when placed units disagree."""
    def nodes(obj, key):
        return [x for x in obj if isinstance(x, list) and x[:1] == [key]]

    def field(obj, key, default=None):
        values = nodes(obj, key)
        if not values:
            return default
        require(len(values) == 1 and len(values[0]) == 2, f"ambiguous {key}")
        value = values[0][1]
        require(isinstance(value, str), f"invalid {key}")
        return json.loads(value) if value.startswith('"') else value

    flags = {"in_pos_files": ("NoPos", "yes"), "in_bom": ("NoBOM", "yes"), "dnp": ("DNP", "no")}
    found = {ref: {} for ref in multiple}
    for path in project.parent.glob("*.kicad_sch"):
        for symbol in placed_symbols(path):
            for group in nodes(symbol, "instances"):
                for proj in nodes(group, "project"):
                    require(len(proj) > 1 and isinstance(proj[1], str), "check instance project")
                    if json.loads(proj[1]) != project.stem:
                        continue
                    for inst in nodes(proj, "path"):
                        ref = field(inst, "reference")
                        if ref not in multiple:
                            continue
                        unit = int(field(inst, "unit", "0"))
                        require(unit > 0 and unit not in found[ref], f"{ref} check unit {unit}")
                        overrides = unique((field(v, "name"), v) for v in nodes(inst, "variant"))
                        require(all(n and n in names for n in overrides), f"{ref} check unit variants")
                        rows = found[ref][unit] = {}
                        for name in names:
                            rows[name] = {}
                            for key, (label, normal) in flags.items():
                                value = field(overrides.get(name, []), key, field(symbol, key, normal))
                                require(value in ("yes", "no"), f"{ref} unit {unit} check {key}")
                                rows[name][label] = "no" if value == normal else "yes"
    for ref, units in found.items():
        require(len(units) == multiple[ref], f"{ref} cannot resolve all schematic units")
        for name in names:
            for label in FLAGS.values():
                row = result[name][ref]
                if any(data[name][label] != row[label] for data in units.values()):
                    detail = ", ".join(f"unit {u} {units[u][name][label]}" for u in sorted(units))
                    row[label] = f"{detail} (XML {row[label]})"


def metadata(path, names, project):
    """A PCB-only hand-fit change can disappear at the next schematic update."""
    result = {name: {} for name in names}
    multiple = {}
    for part in ET.parse(path).findall("./components/comp"):
        ref = part.get("ref")
        reference(ref, result[""])
        units = sorted(u.get("name", "") for u in part.findall("./units/unit"))
        require(units and all(units) and len(set(units)) == len(units), f"{ref} check units")
        if len(units) > 1:
            multiple[ref] = len(units)
        base = {label: "no" for label in FLAGS.values()}
        base["Units"] = ",".join(units)
        for prop in part.findall("property"):
            key = prop.get("name")
            if key in FLAGS:
                base[FLAGS[key]] = "yes"
        for name in names:
            result[name][ref] = base.copy()
        seen = set()
        for variant in part.findall("variants/variant"):
            name = variant.get("name")
            require(name and name in names and name not in seen, f"{ref} check variant {name!r}")
            seen.add(name)
            for prop in variant.findall("property"):
                key = prop.get("name")
                if key in FLAGS:
                    value = prop.get("value")
                    require(value in ("0", "1"), f"{ref} invalid override {key}")
                    result[name][ref][FLAGS[key]] = "yes" if value == "1" else "no"
    require(result[""], "no schematic components")
    if multiple:
        unit_flags(project, names, result, multiple)
    return result


def native(cli, work, *args):
    # Only runtime search paths cross into the isolated KiCad settings directory.
    paths = ("PATH", "LD_LIBRARY_PATH", "DYLD_LIBRARY_PATH", "KICAD_STOCK_DATA_HOME",
             "SYSTEMROOT", "WINDIR")
    runtime = {k: os.getenv(k) for k in paths if os.getenv(k)}
    runtime.update(HOME=str(work), KICAD_CONFIG_HOME=str(work / "config"),
                   XDG_CONFIG_HOME=str(work), XDG_CACHE_HOME=str(work), LC_ALL="C",
                   TMPDIR=str(work), TMP=str(work), TEMP=str(work))
    try:
        p = subprocess.run([cli, *args], cwd=work, env=runtime, capture_output=True,
                           timeout=90, text=True, encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired:
        raise ValueError("kicad-cli timed out after 90 seconds") from None
    if p.returncode or p.stderr.strip():
        reason = (p.stderr or p.stdout).strip()[:240]
        raise ValueError(f"kicad-cli exit {p.returncode} | {reason!r}")
    return p.stdout.strip()


def capture(cli, project, names, smd):
    work = project.parent
    sch, pcb = (project.with_suffix(".kicad_" + ext) for ext in ("sch", "pcb"))
    bom = ["sch", "export", "bom", "--fields", FIELDS, "--labels", ",".join(BOM),
           "--sort-field", "Reference"]
    pos = ["pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both"]
    if smd:
        pos.append("--smd-only")
    builds = {}
    step = "schematic flags"
    try:
        xml = work / "components.xml"
        native(cli, work, "sch", "export", "netlist", "--format", "kicadxml", "-o", xml, sch)
        meta = metadata(xml, names, project)
        for i, name in enumerate(names):
            selection = ["--variant", name] if name else []
            lists = {}
            for job in JOBS:
                step = f"{title(name)} / {job}"
                is_bom = job.startswith("BOM")
                output = work / f"{i}-{job.rstrip('*')}{'-fit' if job.endswith('*') else ''}.csv"
                skip = ["--exclude-dnp"] if job.endswith("*") else []
                native(cli, work, *(bom if is_bom else pos), *selection, *skip,
                       "-o", output, sch if is_bom else pcb)
                rows = read_csv(output, is_bom, name)
                if skip:
                    full = lists[job[:-1]]
                    require(all(full.get(ref) == row for ref, row in rows.items()),
                            "filtered rows conflict with the full export")
                    if is_bom:
                        require(rows.keys() == {r for r in full if not full[r]["DNP"]},
                                "filtered BOM conflicts with DNP flags")
                else:
                    require(rows, "no rows in full export, check the design or filter")
                lists[job] = rows
            lists["SCH"] = meta[name]
            builds[name] = lists
    except (ValueError, OSError, csv.Error, ET.ParseError) as exc:
        raise ValueError(f"{step} | {exc}") from None
    return builds


def display(value):
    if isinstance(value, Decimal):
        return format(value.normalize(), "f")
    if not value or not value.isprintable() or value.strip() != value:
        return json.dumps(value, ensure_ascii=False)
    return value


def changes(a, b):
    if a == b:
        return ""
    if a is None or b is None:
        row = a or b
        if "Value" not in row:
            return "metadata added" if a is None else "metadata removed"
        detail = display(row["Value"])
        if row.get("MPN"):
            detail += " / " + display(row["MPN"])
        return ("qty 0 -> 1" if a is None else "qty 1 -> 0") + f"  ({detail})"
    fields = []
    for key in a:
        if a[key] != b[key]:
            label = {"PosX": "X mm", "PosY": "Y mm", "Rot": "deg"}.get(key, key)
            old, new = display(a[key]), display(b[key])
            if key in ("DNP", "NoBoard") and "Qty" in a:
                old, new = ("yes" if a[key] else "no"), ("yes" if b[key] else "no")
            fields.append(f"{label} {old} -> {new}")
    if fields and "Value" in a:
        if a["Value"] == b["Value"]:
            fields.append(display(a["Value"]))
        fields.append("qty 1")
    return "  ".join(fields)


def list_label(jobs):
    if jobs == list(JOBS):
        return "BOM + POS (both runs)"
    if jobs in (["POS", "POS*"], ["BOM", "BOM*"]):
        return jobs[0] + " (both runs)"
    return " + ".join(jobs)


def differences(before, after):
    refs = set().union(*(table for side in (before, after) for table in side.values()))
    result = {}

    def order(ref):
        return re.sub(r"\d+", lambda m: m[0].zfill(12), ref), ref

    for ref in sorted(refs, key=order):
        lines = {}
        for job in before:
            delta = changes(before[job].get(ref), after[job].get(ref))
            if delta:
                lines.setdefault(delta, []).append(job)
        if lines:
            result[ref] = [f"{list_label(jobs)}  |  {delta}" for delta, jobs in lines.items()]
    return result


def report(original, returned, version, smd, demo):
    summaries, detail = [], []
    count = 0
    width = max(12, *(len(title(name)) for name in original))
    for name, a in original.items():
        b = returned[name]
        edits = differences(a, b)
        count += bool(edits)
        totals = []
        for job in JOBS:
            old, new = len(a[job]), len(b[job])
            totals.append(str(old) if old == new else f"{old}->{new}")
        label = title(name)
        status = f"{len(edits)} changed" if edits else "same"
        summaries.append(f"{label:<{width}} " + "".join(f"{n:>10}" for n in totals) + f"    {status}")
        for ref, lines in edits.items():
            for line in lines:
                detail.append(f"  {label} / {ref}  |  {line}")
    if count:
        verdict = f"{count} of {len(original)} builds changed"
        print("HOLD   |  " + (verdict if len(original) > 1 else "Assembly changed"))
        print("First" + detail[0])
    else:
        print("MATCH  |  No changes in the checked lists or symbol fields")
    scope = "SMD positions" if smd else "all types"
    print(f"\nKiCad {version}   /   original -> return   /   {scope}" + ("   /   Shunt demo" if demo else ""))
    print(f"{'Build':<{width}} " + "".join(f"{job:>10}" for job in JOBS) + "    References")
    print("-" * (width + 57))
    print("\n".join(summaries))
    print("* excludes DNP. Counts are per list. POS uses both sides in mm.")
    if detail[1:]:
        print("\nAlso changed")
        print("\n".join(detail[1:]))
    if count:
        print("\nCheck the schematic for BOM and SCH changes, the board for POS.")
        if len(original) > 1:
            print("Keep the original if the return was meant for one build only.")
        else:
            print("Confirm each change before replacing the original.")
    else:
        print("\nCompared each reference, including symbol flags and units.")
    return int(bool(count))


def simulate(project):
    """Apply a selected value to the base. Only called on the staged Shunt."""
    for suffix in (".kicad_sch", ".kicad_pcb"):
        path = project.with_suffix(suffix)
        data = path.read_bytes()
        old = b'(property "Value" "1k"'
        part = data.partition(old)[0].rpartition(b'(property "Reference" ')[2]
        require(data.count(old) == 1 and part.startswith(b'"R1"'),
                "demo needs the original Shunt files")
        path.write_bytes(data.replace(old, b'(property "Value" "2k2"'))


def main():
    parser = argparse.ArgumentParser(description=__doc__,
        epilog="Exit 0 match, 1 changed, 2 incomplete. Run in a trusted tools directory.")
    parser.add_argument("projects", metavar="PROJECT", nargs="*", help="original then returned .kicad_pro")
    parser.add_argument("--demo", action="store_true", help="change R1 in a temporary Shunt copy (expect 1)")
    parser.add_argument("--smd-only", action="store_true", help="limit both POS exports to SMD footprints")
    args = parser.parse_args()
    if args.demo:
        if args.projects:
            parser.error("--demo uses the Shunt files next to replay.py")
        args.projects = [Path(__file__).resolve().with_name("Shunt.kicad_pro")] * 2
    if len(args.projects) != 2:
        parser.error("give original.kicad_pro and returned.kicad_pro, or --demo")
    labels = ("original", "return")
    step = "inputs"
    try:
        with tempfile.TemporaryDirectory(prefix="replay-") as tmp:
            root = Path(tmp)
            staged = []
            for step, path in zip(labels, args.projects):
                staged.append(stage(path, root / step))
            (a, expected), (b, found) = staged
            step = "build selection"
            if expected != found:
                missing = set(expected) - set(found)
                added = set(found) - set(expected)
                raise ValueError(f"missing {sorted(missing)!r}, added {sorted(added)!r}. No exports run")
            if args.demo:
                simulate(b)
            step = "native CLI"
            exe = shutil.which("kicad-cli")
            require(exe, "install KiCad 10 and put kicad-cli on PATH")
            cli = Path(exe).absolute()
            version = native(cli, root, "version")
            require(re.fullmatch(r"10\.\d+\.\d+[-+.\w]*", version), f"need KiCad 10, got {version!r}")
            results = []
            for step, project in zip(labels, (a, b)):
                results.append(capture(cli, project, ["", *expected], args.smd_only))
        return report(*results, version, args.smd_only, args.demo)
    except (OSError, ValueError, csv.Error, RecursionError) as exc:
        print(f"INCOMPLETE  |  {step}  |  {exc}", file=sys.stderr)
        print("Keep the original. Resolve the input or export problem and rerun.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
