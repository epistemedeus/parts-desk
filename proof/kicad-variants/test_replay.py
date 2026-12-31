"""Run beside replay.py and the original Shunt with python3 -I test_replay.py."""
import csv
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "replay.py"
SPEC = importlib.util.spec_from_file_location("replay", SCRIPT)
tool = importlib.util.module_from_spec(SPEC)
sys.dont_write_bytecode = True
SPEC.loader.exec_module(tool)


class Replay(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.a = HERE / "Shunt.kicad_pro"
        self.b, _ = tool.stage(self.a, self.tmp / "return with spaces")
        self.sch = self.b.with_suffix(".kicad_sch")
        self.pcb = self.b.with_suffix(".kicad_pcb")

    def compare(self, code, *messages):
        def files():
            return {p.name: p.read_bytes() for p in self.b.parent.iterdir()}
        snapshot = files()
        p = subprocess.run([sys.executable, "-I", SCRIPT, self.a, self.b], cwd=self.tmp,
                           text=True, capture_output=True, timeout=180)
        self.assertEqual(files(), snapshot)
        text = p.stdout + p.stderr
        self.assertEqual(p.returncode, code, text)
        self.assertTrue(text.startswith(["MATCH", "HOLD", "INCOMPLETE"][code]), text)
        for message in messages:
            self.assertIn(message, text)
        return text

    def test_round_trip(self):
        tool.simulate(self.b)
        text = self.compare(1, "2 of 3", "Default / R1", '"Bench" / R1',
                            "BOM + POS (both runs)", "Value 1k -> 2k2", "qty 1")
        self.assertNotIn('"Trim" /', text)
        for p in (self.sch, self.pcb):
            shutil.copyfile(HERE / p.name, p)
        self.compare(0, "Default", '"Bench"', '"Trim"')

    def test_same_counts_different_members(self):
        self.sch.write_text(self.sch.read_text().replace("(in_bom no)", "SWAP")
                            .replace("(in_pos_files no)", "(in_bom no)")
                            .replace("SWAP", "(in_pos_files no)"))
        self.pcb.write_text(self.pcb.read_text().replace("exclude_from_pos_files", "SWAP")
                            .replace("exclude_from_bom", "exclude_from_pos_files")
                            .replace("SWAP", "exclude_from_bom"))
        text = self.compare(1, '"Bench" / R3', '"Bench" / R4', "qty 0 -> 1", "qty 1 -> 0")
        self.assertRegex(text, r'"Bench"\s+5\s+4\s+5\s+4\s+2 changed')
        self.assertNotIn("Default /", text)

    def test_only_symbol_flag_lost(self):
        self.sch.write_text(self.sch.read_text().replace("(in_pos_files no)", "(in_pos_files yes)"))
        self.compare(1, '"Bench" / R4', "SCH", "NoPos yes -> no")

    def test_second_unit_flag(self):
        # KiCad can keep one component property even if only unit 2 changed.
        def symbol(unit, fit):
            return (f'(symbol (in_pos_files {fit}) (instances (project "Shunt" '
                    f'(path "/sheet" (reference "U1") (unit {unit})))))')

        def flags():
            rows = {"": {"U1": {"NoPos": "yes", "NoBOM": "no", "DNP": "no"}}}
            tool.unit_flags(self.b, [""], rows, {"U1": 2})
            return rows[""]["U1"]

        self.sch.write_text("(kicad_sch " + symbol(1, "no") + ")")
        with self.assertRaisesRegex(ValueError, "resolve all"):
            flags()
        other = self.sch.with_name("other.kicad_sch")
        other.write_text("(kicad_sch " + symbol(2, "no") + ")")
        before = flags()
        self.assertEqual(before["NoPos"], "yes")
        other.write_text("(kicad_sch " + symbol(2, "yes") + ")")
        self.assertIn("NoPos yes -> unit 1 yes, unit 2 no", tool.changes(before, flags()))

        for flag, label in (("in_bom no", "NoBOM"), ("dnp yes", "DNP")):
            second = symbol(2, "no").replace("(instances", f"({flag}) (instances")
            other.write_text("(kicad_sch " + second + ")")
            self.assertIn(f"{label} no -> unit 1 no, unit 2 yes", tool.changes(before, flags()))

    def test_part_and_side(self):
        before, tag, rest = self.sch.read_text().partition('(property "Reference" "R1"')
        self.sch.write_text(before + tag + rest.replace('(property "Description" ""',
                                                       '(property "MPN" "ALT-1"', 1))
        before, at, rest = self.pcb.read_text().partition("(at 100 66)")
        self.pcb.write_text(before.rpartition('(layer "F.Cu")')[0] + '(layer "B.Cu")'
                            + before.rpartition('(layer "F.Cu")')[2] + at + rest)
        self.compare(1, 'MPN "" -> ALT-1', "Side top -> bottom")

    def test_move(self):
        self.pcb.write_text(self.pcb.read_text().replace("(at 100 66)", "(at 101 67 90)"))
        self.compare(1, "POS (both runs)", "X mm 100 -> 101", "Y mm -66 -> -67", "deg 0 -> 90")

    def test_inventory(self):
        original = json.loads(self.b.read_text())
        variants = original["schematic"]["variants"]
        for name, msg in (("Other", "missing ['Trim'], added ['Other']"), ("Bench", "duplicate"), ("", "invalid")):
            variants[0]["name"] = name
            self.b.write_text(json.dumps(original))
            self.compare(2, msg)
        variants.pop(0)
        self.b.write_text(json.dumps(original))
        self.compare(2, "missing ['Trim']", "No exports run")

    def test_incomplete(self):
        self.pcb.write_bytes(b"")
        self.compare(2, "nonempty", "Shunt.kicad_pcb")
        self.sch.write_text('(kicad_sch (sheet (property "Sheetfile" "missing.kicad_sch")))')
        shutil.copyfile(HERE / self.pcb.name, self.pcb)
        self.compare(2, "missing.kicad_sch")
        self.b.write_text("{}", encoding="utf-8")
        self.compare(2, "schematic settings")

    def test_reject_bad_rows_and_fallback(self):
        p = self.tmp / "test.csv"
        row = ["R1", "1k", "0805", "1", "", "", "", "", "", "", ""]
        for data in ([], [["wrong"]], [tool.BOM, row, row], [tool.BOM, row[:-1]]):
            with p.open("w", newline="") as f:
                csv.writer(f).writerows(data)
            with self.assertRaises(ValueError):
                tool.read_csv(p, True, "")
        with p.open("w", newline="") as f:
            csv.writer(f).writerows([tool.BOM, row])
        with self.assertRaisesRegex(ValueError, "different build"):
            tool.read_csv(p, True, "Trim")

    def test_header_only_board(self):
        self.pcb.write_text("(kicad_pcb (version 20260206) (generator pcbnew))")
        self.compare(2, "POS")

    def test_independent_lists(self):
        a = {"BOM": {"R4": {"Value": "22k"}}, "POS": {"R3": {"Value": "10k"}}}
        self.assertEqual(tool.differences(a, a), {})
        self.assertEqual(tool.changes({"DNP": "no"}, {"DNP": "yes"}), "DNP no -> yes")
        for key in ("Side", "Package", "MPN", "NoBoard", "DNP", "Units", "Unit", "Footprint"):
            self.assertIn(key, tool.changes({key: ""}, {key: "changed"}))


if __name__ == "__main__":
    unittest.main(verbosity=2)
