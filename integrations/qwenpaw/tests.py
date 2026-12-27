#!/usr/bin/env python3
"""Gold, negative, recovery and residual tests for the quote-check adapter."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PINNED_DATASET = "fbfdf895a066ca29e836274a2a9bf289b53b6cbcbf3ba94bd307b0819b566ad6"
PINNED_CATALOG = "8bb4faee8518306bfe3c16598c5dc5370dfdd91bd67ef3c65d7e4e9bf0b12cfd"
BUILD_DIR = Path(tempfile.mkdtemp(prefix="parts-quote-check-build-"))


def _load(module_name: str, path: Path):
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _build(out: Path) -> Path:
    subprocess.check_call(
        [sys.executable, str(HERE / "build.py"), "--out", str(out)],
        cwd=str(HERE),
    )
    plugin = out / "parts-quote-check"
    if not (plugin / "quote_check.py").is_file():
        plugin = out / "parts-quote-check-build"
    return plugin


PLUGIN = _build(BUILD_DIR)
quote_check = _load("parts_desk_qwenpaw_quote_check_test", PLUGIN / "quote_check.py")
records = _load("parts_desk_qwenpaw_records_test", PLUGIN / "catalog.py")


class QuoteCheckTests(unittest.TestCase):
    def test_build_matches_current_source(self):
        self.assertEqual((PLUGIN / "quote_check.py").read_bytes(), (HERE / "quote_check.py").read_bytes())
        self.assertEqual((PLUGIN / "README.md").read_bytes(), (HERE / "README.md").read_bytes())
        self.assertEqual((PLUGIN / "main.py").read_bytes(), (HERE / "main.py").read_bytes())
        self.assertEqual((PLUGIN / "plugin.json").read_bytes(), (HERE / "plugin.json").read_bytes())

    def test_pinned_records_match_parts_desk(self):
        pins = quote_check.verify_pinned_records()
        self.assertEqual(pins["dataset_sha256"], PINNED_DATASET)
        self.assertEqual(pins["catalog_sha256"], PINNED_CATALOG)
        self.assertEqual(records.dataset_sha256(), PINNED_DATASET)
        live = records.part_record("ST-3215-C046")
        self.assertEqual(live["ratio"]["status"], "disagree")
        self.assertEqual(live["ratio"]["project_claim"], "1/147")
        self.assertEqual(live["ratio"]["readings"][0]["cover"], "1/191")
        self.assertEqual(live["ratio"]["readings"][0]["table"], "1/147")

    def test_gold_c046_label_keeps_contradiction(self):
        result = quote_check.check_quoted_part({"label": "ST-3215-C046"})
        self.assertTrue(result["ok"])
        self.assertEqual(result["decision"], "ask_supplier")
        self.assertEqual(result["comparison"], "lookup")
        self.assertEqual(result["quoted_lines"], [])
        codes = {row["code"] for row in result["findings"]}
        self.assertIn("c046_sheet_contradiction", codes)
        self.assertIn("1:191", result["question"]["en"])
        self.assertIn("1/147", result["question"]["en"])
        self.assertIn("1:191", result["question"]["zh"])
        self.assertIn("SO101", result["question"]["en"])
        self.assertTrue(any(row["id"] == "c046-akizuki" for row in result["sources"]))

    def test_gold_openarm_label_is_lookup_not_offer(self):
        result = quote_check.check_quoted_part({"label": "openarm"})
        self.assertTrue(result["ok"])
        self.assertEqual(result["decision"], "ask_supplier_revision")
        self.assertEqual(result["comparison"], "lookup")
        self.assertEqual(result["lot_confirmation"], "not_applicable")
        self.assertEqual(result["quoted_lines"], [])
        self.assertIn("DM-J4340P-2EC", result["question"]["en"])
        self.assertIn("DM-J4340-2EC", result["question"]["zh"])

    def test_gold_two_suffixes_named_v11_need_lot_confirmation(self):
        result = quote_check.check_quoted_part(
            {
                "label": "openarm",
                "lines": [
                    {"quoted_sku": "DM-J4340P-2EC", "joint": "J3", "revision": "V1.1"},
                    {"quoted_sku": "DM-J4340-2EC", "joint": "J4", "revision": "V1.1"},
                ],
            }
        )
        self.assertEqual(result["decision"], "confirm_named_revision")
        self.assertEqual(result["comparison"], "technical_match")
        self.assertEqual(result["lot_confirmation"], "required")
        self.assertFalse(any(row["code"] in {"missing_p", "reversal", "omitted_revision"} for row in result["findings"]))
        torque = result["values"][0]["torque_for_quoted_revision"]
        self.assertEqual(torque["rated_n_m"], 12.0)
        self.assertEqual(torque["peak_n_m"], 40.0)
        self.assertIn("V1.1", result["question"]["en"])
        self.assertIn("V1.1", result["question"]["zh"])
        self.assertIn("DM-J4340P-2EC", result["question"]["en"])
        self.assertIn("DM-J4340-2EC", result["question"]["en"])
        self.assertNotIn("stock", result["question"]["en"].lower())
        self.assertNotIn("genuine", result["question"]["en"].lower())
        self.assertNotIn("authentic", result["next_action"]["en"].lower())

    def test_negative_unknown_sku_is_not_rewritten_from_target(self):
        result = quote_check.check_quoted_part(
            {
                "label": "openarm",
                "joint": "J3",
                "quoted_sku": "DM-J4340X-2EC",
                "revision": "V1.1",
            }
        )
        self.assertEqual(result["decision"], "hold_quoted_substitution")
        self.assertNotEqual(result["decision"], "confirm_named_revision")
        line = result["quoted_lines"][0]
        self.assertEqual(line["quoted_sku_raw"], "DM-J4340X-2EC")
        self.assertIsNone(line["quoted_sku"])
        self.assertTrue(any(row["code"] == "unknown_quoted_sku" for row in result["findings"]))
        self.assertFalse(any(row.get("torque_for_quoted_revision") for row in result["values"]))
        self.assertFalse(any(row.get("part_id") == "DM-J4340P-2EC" and row.get("quoted_joint") == "J3" for row in result["values"]))
        self.assertEqual(result["expected"], [{"joint": "J3", "sku": "DM-J4340P-2EC"}])
        self.assertIn("DM-J4340X-2EC", result["question"]["en"])
        self.assertIn("DM-J4340X-2EC", result["question"]["zh"])
        self.assertIn("DM-J4340P-2EC", result["question"]["en"])
        self.assertIn("J3", result["question"]["en"])
        self.assertIn("J3", result["question"]["zh"])
        self.assertNotEqual(line["quoted_sku"], "DM-J4340P-2EC")

    def test_negative_so101_unknown_sku_asks_about_so101(self):
        result = quote_check.check_quoted_part(
            {"label": "so101", "quoted_sku": "ST-3215-C099", "ratio": "1/147"}
        )
        self.assertEqual(result["decision"], "hold_quoted_substitution")
        self.assertIn("ST-3215-C099", result["question"]["en"])
        self.assertIn("SO101", result["question"]["en"])
        self.assertNotIn("OpenArm", result["question"]["en"])
        self.assertIn("1:191", result["question"]["en"])
        self.assertIn("1/147", result["question"]["zh"])
        self.assertEqual(result["quoted_lines"][0]["quoted_sku_raw"], "ST-3215-C099")
        self.assertIsNone(result["quoted_lines"][0]["quoted_sku"])

    def test_negative_unrecognized_revisions_do_not_map_ratings(self):
        for revision in ("V1.2", "V10", "V11"):
            result = quote_check.check_quoted_part(
                {
                    "label": "openarm",
                    "joint": "J3",
                    "quoted_sku": "DM-J4340P-2EC",
                    "revision": revision,
                }
            )
            self.assertEqual(result["decision"], "hold_unrecognized_revision", revision)
            self.assertEqual(result["quoted_lines"][0]["revision_raw"], revision)
            self.assertIsNone(result["quoted_lines"][0]["revision"])
            self.assertTrue(any(row["code"] == "unrecognized_revision" for row in result["findings"]))
            torque = result["values"][0].get("torque_for_quoted_revision")
            self.assertIsNone(torque, revision)
            self.assertIn(revision, result["question"]["en"])
            self.assertIn(revision, result["question"]["zh"])

    def test_negative_absent_or_contradicting_target_blocks_acceptance(self):
        absent = quote_check.check_quoted_part(
            {"label": "openarm", "quoted_sku": "DM-J4340P-2EC", "revision": "V1.1"}
        )
        self.assertEqual(absent["decision"], "hold_target")
        self.assertTrue(any(row["code"] == "missing_target" for row in absent["findings"]))
        contradict = quote_check.check_quoted_part(
            {
                "label": "DM-J4340P-2EC",
                "joint": "J4",
                "quoted_sku": "DM-J4340P-2EC",
                "revision": "V1.1",
            }
        )
        self.assertNotEqual(contradict["decision"], "confirm_named_revision")
        codes = {row["code"] for row in contradict["findings"]}
        self.assertTrue({"target_contradicts_label", "extra_p"} & codes)

    def test_negative_missing_sku_unknown_joint_alias_and_mixed(self):
        missing = quote_check.check_quoted_part(
            {"label": "openarm", "joint": "J3", "revision": "V1.1"}
        )
        self.assertEqual(missing["decision"], "hold_missing_sku")
        unknown_joint = quote_check.check_quoted_part(
            {
                "label": "openarm",
                "joint": "J5",
                "quoted_sku": "DM-J4340P-2EC",
                "revision": "V1.1",
            }
        )
        self.assertEqual(unknown_joint["decision"], "hold_target")
        self.assertTrue(any(row["code"] == "unknown_joint" for row in unknown_joint["findings"]))
        alias = quote_check.check_quoted_part(
            {
                "label": "J4340P",
                "joint": "J3",
                "quoted_sku": "J4340",
                "revision": "V1.1",
            }
        )
        self.assertNotEqual(alias["decision"], "confirm_named_revision")
        self.assertTrue(any(row["code"] == "alias_conflict" for row in alias["findings"]))
        self.assertIn("J4340", alias["question"]["en"] + alias["question"]["zh"] + str(alias["findings"]))
        mixed = quote_check.check_quoted_part(
            {
                "label": "openarm",
                "lines": [
                    {"quoted_sku": "DM-J4340P-2EC", "joint": "J3", "revision": "V1.1"},
                    {"quoted_sku": "DM-J4340X-2EC", "joint": "J4", "revision": "V1.1"},
                ],
            }
        )
        self.assertNotEqual(mixed["decision"], "confirm_named_revision")
        codes = {row["code"] for row in mixed["findings"]}
        self.assertIn("unknown_quoted_sku", codes)
        self.assertIn("mixed_known_unknown", codes)
        self.assertIn("DM-J4340X-2EC", mixed["question"]["en"])
        self.assertIn("J4", mixed["question"]["en"])
        self.assertIn("DM-J4340-2EC", mixed["question"]["en"])
        self.assertNotIn("for J3", mixed["question"]["en"])

    def test_negative_duplicate_joint_any_order_and_buried_top_level(self):
        first = quote_check.check_quoted_part(
            {
                "label": "openarm",
                "lines": [
                    {"quoted_sku": "DM-J4340P-2EC", "joint": "J3", "revision": "V1.1"},
                    {"quoted_sku": "DM-J4340-2EC", "joint": "J3", "revision": "V1.1"},
                    {"quoted_sku": "DM-J4340-2EC", "joint": "J4", "revision": "V1.1"},
                ],
            }
        )
        second = quote_check.check_quoted_part(
            {
                "label": "openarm",
                "lines": [
                    {"quoted_sku": "DM-J4340-2EC", "joint": "J4", "revision": "V1.1"},
                    {"quoted_sku": "DM-J4340-2EC", "joint": "J3", "revision": "V1.1"},
                    {"quoted_sku": "DM-J4340P-2EC", "joint": "J3", "revision": "V1.1"},
                ],
            }
        )
        self.assertEqual(first["decision"], "hold_duplicate_joint")
        self.assertEqual(second["decision"], "hold_duplicate_joint")
        buried = quote_check.check_quoted_part(
            {
                "label": "openarm",
                "quoted_sku": "DM-J4340-2EC",
                "joint": "J3",
                "revision": "V1.1",
                "lines": [
                    {"quoted_sku": "DM-J4340P-2EC", "joint": "J3", "revision": "V1.1"},
                    {"quoted_sku": "DM-J4340-2EC", "joint": "J4", "revision": "V1.1"},
                ],
            }
        )
        self.assertEqual(buried["decision"], "hold_buried_quote")
        self.assertTrue(any(row["code"] == "buried_top_level" for row in buried["findings"]))

    def test_negative_reversal_omitted_revision_and_c046_ratio(self):
        reversed_quote = quote_check.check_quoted_part(
            {
                "label": "openarm",
                "lines": [
                    {"quoted_sku": "DM-J4340-2EC", "joint": "J3"},
                    {"quoted_sku": "DM-J4340P-2EC", "joint": "J4"},
                ],
            }
        )
        self.assertEqual(reversed_quote["decision"], "hold_reversal")
        omitted = quote_check.check_quoted_part(
            {
                "label": "openarm",
                "lines": [
                    {"quoted_sku": "DM-J4340P-2EC", "joint": "J3"},
                    {"quoted_sku": "DM-J4340-2EC", "joint": "J4"},
                ],
            }
        )
        self.assertEqual(omitted["decision"], "ask_supplier_revision")
        c046 = quote_check.check_quoted_part(
            {
                "label": "ST-3215-C046",
                "quoted_sku": "ST-3215-C046",
                "ratio": "1/191",
                "revision": "V1.1",
            }
        )
        self.assertEqual(c046["decision"], "hold_ratio_mismatch")
        codes = {row["code"] for row in c046["findings"]}
        self.assertIn("c046_sheet_contradiction", codes)
        self.assertIn("ratio_mismatch", codes)
        self.assertIn("c046_revision_unlisted", codes)
        self.assertIn("1/147", c046["question"]["zh"])
        self.assertIn("SO101", c046["question"]["en"])

    def test_recovery_second_quote_changes_answer(self):
        first = quote_check.check_quoted_part(
            {
                "label": "openarm",
                "lines": [
                    {"quoted_sku": "DM-J4340-2EC", "joint": "J3"},
                    {"quoted_sku": "DM-J4340P-2EC", "joint": "J4"},
                ],
            }
        )
        second = quote_check.check_quoted_part(
            {
                "label": "openarm",
                "lines": [
                    {
                        "quoted_sku": "DM-J4340P-2EC",
                        "joint": "J3",
                        "revision": "V1.1",
                        "ratio": "40:1",
                    },
                    {
                        "quoted_sku": "DM-J4340-2EC",
                        "joint": "J4",
                        "revision": "V1.1",
                        "ratio": "40:1",
                    },
                ],
            }
        )
        self.assertEqual(first["decision"], "hold_reversal")
        self.assertEqual(second["decision"], "confirm_named_revision")
        self.assertNotEqual(first["next_action"]["en"], second["next_action"]["en"])
        self.assertIn("DM-J4340P-2EC", first["question"]["en"])
        self.assertIn("V1.1", second["question"]["en"])

    def test_cli_from_other_cwd_and_no_generic_catalog_module(self):
        payload = json.dumps({"label": "ST-3215-C046"})
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "catalog.py").write_text("raise RuntimeError('hostile catalog')\n", encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(PLUGIN / "quote_check.py")],
                input=payload,
                text=True,
                capture_output=True,
                cwd=tmp,
                check=False,
            )
            source = subprocess.run(
                [sys.executable, str(HERE / "quote_check.py")],
                input=payload,
                text=True,
                capture_output=True,
                cwd=tmp,
                check=False,
            )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(source.returncode, 0, source.stderr)
        result = json.loads(proc.stdout)
        source_result = json.loads(source.stdout)
        self.assertEqual(result["decision"], "ask_supplier")
        self.assertEqual(source_result["decision"], result["decision"])
        self.assertEqual(source_result["question"], result["question"])
        self.assertNotIn("catalog", sys.modules)

    def test_rejects_private_bom_and_unknown_label(self):
        blocked = quote_check.check_quoted_part({"label": "openarm", "bom": "private"})
        self.assertFalse(blocked["ok"])
        unknown = quote_check.check_quoted_part({"label": "NEMA-17"})
        self.assertFalse(unknown["ok"])
        self.assertEqual(unknown["error"], "unknown_part")
        malformed = quote_check.check_quoted_part({"label": "???"})
        self.assertFalse(malformed["ok"])

    def test_catalog_file_hashes_and_source_tree_has_no_record_copies(self):
        catalog_hash = hashlib.sha256((PLUGIN / "catalog.py").read_bytes()).hexdigest()
        dataset_hash = hashlib.sha256((PLUGIN / "dataset.json").read_bytes()).hexdigest()
        self.assertEqual(catalog_hash, PINNED_CATALOG)
        self.assertEqual(dataset_hash, PINNED_DATASET)
        self.assertFalse((HERE / "catalog.py").exists())
        self.assertFalse((HERE / "dataset.json").exists())
        archive = BUILD_DIR / "plugin.tgz"
        self.assertTrue(archive.is_file())
        with tarfile.open(archive, "r:gz") as tar:
            names = tar.getnames()
        self.assertIn("parts-quote-check/catalog.py", names)
        self.assertIn("parts-quote-check/dataset.json", names)

    def test_build_does_not_erase_unrelated_files_and_is_repeatable(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            plugin = out / "parts-quote-check"
            plugin.mkdir()
            keeper = plugin / "notes.txt"
            keeper.write_text("keep me\n", encoding="utf-8")
            built = _build(out)
            self.assertTrue(keeper.is_file())
            self.assertEqual(keeper.read_text(encoding="utf-8"), "keep me\n")
            self.assertTrue((built / "quote_check.py").is_file())
            first = (out / "plugin.tgz").read_bytes()
        with tempfile.TemporaryDirectory() as tmp_a, tempfile.TemporaryDirectory() as tmp_b:
            _build(Path(tmp_a))
            _build(Path(tmp_b))
            self.assertEqual((Path(tmp_a) / "plugin.tgz").read_bytes(), (Path(tmp_b) / "plugin.tgz").read_bytes())
            self.assertEqual(hashlib.sha256(first).hexdigest(), hashlib.sha256((Path(tmp_a) / "plugin.tgz").read_bytes()).hexdigest())

    def test_packaged_questions_keep_english_and_chinese(self):
        cases = [
            {"label": "ST-3215-C046"},
            {"label": "openarm", "joint": "J3", "quoted_sku": "DM-J4340X-2EC", "revision": "V1.1"},
            {
                "label": "openarm",
                "lines": [
                    {"quoted_sku": "DM-J4340P-2EC", "joint": "J3", "revision": "V1.1"},
                    {"quoted_sku": "DM-J4340-2EC", "joint": "J4", "revision": "V1.1"},
                ],
            },
        ]
        for payload in cases:
            result = quote_check.check_quoted_part(payload)
            self.assertTrue(result["question"]["en"])
            self.assertTrue(result["question"]["zh"])
            self.assertTrue(result["next_action"]["en"])
            self.assertTrue(result["next_action"]["zh"])
            self.assertNotIn("\u2014", result["question"]["en"] + result["question"]["zh"])
            self.assertNotIn("\u2013", result["question"]["en"] + result["question"]["zh"])

    def test_conflicting_quoted_line_is_never_fully_affirmative(self):
        result = quote_check.check_quoted_part(
            {
                "label": "openarm",
                "lines": [
                    {"quoted_sku": "DM-J4340-2EC", "joint": "J3", "revision": "V1.1"},
                    {"quoted_sku": "DM-J4340P-2EC", "joint": "J4", "revision": "V1.1"},
                ],
            }
        )
        self.assertNotEqual(result["decision"], "confirm_named_revision")
        self.assertNotEqual(result["comparison"], "technical_match")
        self.assertEqual(result["lot_confirmation"], "blocked")


if __name__ == "__main__":
    unittest.main(verbosity=2)
