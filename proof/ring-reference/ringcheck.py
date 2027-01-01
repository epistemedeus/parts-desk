"""Offline check for this flat KiCad 6 project and AutoBOM ZIP. Python 3.8+."""
import argparse
import csv
import io
import re
import sys
import zipfile
from pathlib import Path


def parse(file):
    # Keep quoted text (including parentheses) together. Never skip bad tokens.
    stack = [[]]
    for token in re.findall(r'"(?:\\.|[^"\\])*"|[^\s()"]+|[()"]', file.read_text(encoding="utf8")):
        if token == "(":
            stack.append([])
        elif token == ")":
            if len(stack) < 2 or not stack[-1]:
                raise ValueError("bad closing parenthesis")
            node = stack.pop()
            stack[-1].append(node)
        elif token == '"':
            raise ValueError("unterminated string")
        else:
            stack[-1].append(token[1:-1] if token.startswith('"') else token)
    if len(stack) != 1 or len(stack[0]) != 1 or not isinstance(stack[0][0], list):
        raise ValueError(f"bad S-expression in {file}")
    return stack[0][0]


def children(node, *prefix):
    return [x for x in node if isinstance(x, list) and x[:len(prefix)] == list(prefix)]


def one(node, *prefix):
    matches = children(node, *prefix)
    if len(matches) != 1:
        raise ValueError(f"expected one {prefix}, got {len(matches)}")
    return matches[0][len(prefix)]


def insert(table, key, value):
    if not key or key in table:
        raise ValueError(f"missing or duplicate key {key!r}")
    table[key] = value


def same_keys(left, right, names):
    if left.keys() != right.keys():
        raise ValueError(f"{names} only left {sorted(left.keys()-right.keys())}, "
                         f"only right {sorted(right.keys()-left.keys())}")


def sources(directory):
    sch = parse(directory / "ringLight.kicad_sch")
    pcb = parse(directory / "ringLight.kicad_pcb")
    if (sch[0], one(sch, "version"), pcb[0], one(pcb, "version")) != (
            "kicad_sch", "20211123", "kicad_pcb", "20211014") or children(sch, "sheet"):
        raise ValueError("expected flat KiCad 6 files")
    symbols, instances, board = {}, {}, {}
    for s in children(sch, "symbol"):
        data = tuple(one(s, "property", p) for p in ("Reference", "Value", "Footprint"))
        insert(symbols, "/" + one(s, "uuid"), data)
    table, = children(sch, "symbol_instances")
    for p in children(table, "path"):
        insert(instances, p[1], (one(p, "reference"), one(p, "value"), one(p, "footprint")))
    same_keys(symbols, instances, "symbols / instances")
    for path in symbols:
        if symbols[path] != instances[path]:
            raise ValueError(f"symbol / instance disagreement at {path}")
    for f in children(pcb, "footprint"):
        attrs, = children(f, "attr")
        ref = one(f, "fp_text", "reference")
        if not children(f, "path"):
            if {"exclude_from_bom", "exclude_from_pos_files"} <= set(attrs):
                continue
            raise ValueError(f"{ref} has no PCB path")
        data = ref, one(f, "fp_text", "value"), f[1]
        insert(board, one(f, "path"), data)
    physical = {k: v for k, v in instances.items() if v[2]}
    same_keys(physical, board, "schematic with footprint / board")
    return physical, board


def rows(archive, name, required):
    member = "export/ringLight/" + name
    if archive.namelist().count(member) != 1:
        raise ValueError(f"expected one {member}")
    with archive.open(member) as f:
        reader = csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig", newline=""), strict=True)
        if not set(required) <= set(reader.fieldnames or []):
            raise ValueError(f"unexpected header in {member}")
        yield from reader


def check(args):
    sch, pcb = sources(args.directory)
    selected = re.compile(re.escape(args.prefix) + r"[0-9]+").fullmatch
    bom, pos = {}, {}
    with zipfile.ZipFile(args.zip) as z:
        for r in rows(z, "ringLight-bom.csv", ["References", "Quantity Per PCB", "Value", "Footprint"]):
            refs = r["References"].split()
            if len(refs) != int(r["Quantity Per PCB"]):
                raise ValueError("BOM quantity differs from number of references")
            for ref in refs:
                if selected(ref):
                    insert(bom, ref, (r["Value"], r["Footprint"]))
        for side in ("top", "bottom"):
            for r in rows(z, f"gerbers/ringLight-{side}_pos.csv", ["Ref", "Val", "Package", "Side"]):
                if selected(r["Ref"]):
                    if r["Side"] != side:
                        raise ValueError(f"unexpected side in {side} file")
                    insert(pos, r["Ref"], (r["Val"], r["Package"]))

    def project(source):
        result = {}
        for ref, value, footprint in source.values():
            if selected(ref):
                insert(result, ref, (value, footprint.split(":")[-1]))
        return result

    failed = False
    for label, source, emitted in (("SCH / BOM", sch, bom), ("PCB / POS", pcb, pos)):
        expected = project(source)
        if not expected:
            raise ValueError(f"{label} empty selection")
        missing = sorted(expected.items() - emitted.items())
        extra = sorted(emitted.items() - expected.items())
        print(label, len(expected), len(emitted), "missing", missing, "extra", extra)
        failed |= bool(missing or extra)
    print("BOM only", sorted(bom.keys()-pos.keys()), "POS only", sorted(pos.keys()-bom.keys()))
    for path, left in sch.items():
        right = pcb[path]
        if selected(left[0]) or selected(right[0]):
            print(path, left[0], right[0], "same" if left == right else "different")
            if not args.projections_only and left != right:
                failed = True
    return int(failed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip", type=Path)
    parser.add_argument("directory", type=Path, help="contains ringLight.kicad_sch and ringLight.kicad_pcb")
    parser.add_argument("--prefix", default="C", help="reference prefix, e.g. D for the LED control")
    parser.add_argument("--projections-only", action="store_true",
                        help="require each export to match its source, allow cross-source differences")
    try:
        sys.exit(check(parser.parse_args()))
    except (OSError, ValueError, TypeError, IndexError, AttributeError, csv.Error, zipfile.BadZipFile) as e:
        parser.error(str(e))
