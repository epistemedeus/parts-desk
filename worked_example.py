#!/usr/bin/env python3
"""Fictional neighboring comparison against the local offline kit.

Usage, from the repository root:
  python3 worked_example.py

The included sample and this neighboring packet are synthetic. They are not
quotes, stock records, or certificates. The script uses a temporary directory,
calls the kit CLI, and prints the before and after decision. No order is placed.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
UNITS = {"voltage": "V", "mass": "g", "torque": "N.m", "ratio": "ratio"}


def neighboring_packet(cheap_revision, budget_cents=77500):
    return {
        "schema": "parts-offer-kit.v1",
        "note": "Fictional neighboring dry run. Not a quote, stock record, or certificate.",
        "buyer": {
            "name": "fictional neighboring shop",
            "currency": "USD",
            "destination": "TEST-DEST",
            "delivery_terms": "DDP",
            "budget_name": "neighbor-limit",
            "budget_cents": budget_cents,
            "bus": "can",
            "gsxt_required": False,
            "units": UNITS,
        },
        "lines": [
            {"sku": "DM-J4340P-2EC", "qty": 2, "joint": "J3", "revision": "V1.1", "voltage_v": 24.0, "ratio": "40:1"},
            {"sku": "DM-J4340-2EC", "qty": 2, "joint": "J4", "revision": "V1.1", "voltage_v": 24.0, "ratio": "40:1"},
        ],
        "offers": [
            {
                "supplier": "fictional-low-unit",
                "currency": "USD",
                "destination": "TEST-DEST",
                "delivery_terms": "DDP",
                "freight_cents": 400,
                "units": UNITS,
                "lines": [
                    {"sku": "DM-J4340P-2EC", "qty": 2, "joint": "J3", "revision": cheap_revision, "unit_cents": 18000, "moq": 1, "capacity": 8, "voltage_v": 24.0, "bus": "can", "mass_mg": 375000},
                    {"sku": "DM-J4340-2EC", "qty": 2, "joint": "J4", "revision": cheap_revision, "unit_cents": 18000, "moq": 1, "capacity": 8, "voltage_v": 24.0, "bus": "can", "mass_mg": 362000},
                ],
            },
            {
                "supplier": "fictional-named-rev",
                "currency": "USD",
                "destination": "TEST-DEST",
                "delivery_terms": "DDP",
                "freight_cents": 1500,
                "units": UNITS,
                "lines": [
                    {"sku": "DM-J4340P-2EC", "qty": 2, "joint": "J3", "revision": "V1.1", "unit_cents": 19000, "moq": 1, "capacity": 8, "voltage_v": 24.0, "bus": "can", "mass_mg": 375000},
                    {"sku": "DM-J4340-2EC", "qty": 2, "joint": "J4", "revision": "V1.1", "unit_cents": 19000, "moq": 1, "capacity": 8, "voltage_v": 24.0, "bus": "can", "mass_mg": 362000},
                ],
            },
        ],
    }


def run(args):
    return subprocess.run(
        [sys.executable, "-B", *args],
        cwd=str(ROOT / "offline"),
        capture_output=True,
        text=True,
        check=False,
    )


def run_packet(packet, private_name: str):
    with tempfile.TemporaryDirectory(prefix="worked-") as tmp:
        packet_path = Path(tmp) / "packet.json"
        private_path = Path(tmp) / private_name
        packet_path.write_text(json.dumps(packet), encoding="utf-8")
        proc = run(["client.py", "run", "--input", str(packet_path), "--private-out", str(private_path)])
        public = json.loads(proc.stdout) if proc.stdout.strip() else {}
        private = json.loads(private_path.read_text(encoding="utf-8")) if private_path.exists() else {}
        return proc.returncode, public, private


def main() -> int:
    sample = run(["client.py", "sample"])
    sample_public = json.loads(sample.stdout)
    ask = json.loads(run(["hardware_compiler.py", "sample", "--example", "openarm_j3_j4"]).stdout)["next_ask"]

    before_code, before_public, before_private = run_packet(neighboring_packet(None), "before.private.json")
    after_code, after_public, after_private = run_packet(neighboring_packet("V1.1"), "after.private.json")
    under_code, under_public, _under_private = run_packet(neighboring_packet(None, 77499), "under.private.json")

    print("source", "fictional sample.json and neighboring packet in this repository")
    print("sample_status", sample_public["status"], "feasible", sample_public["feasible"])
    print("before_missing_revision_supplier", before_private["plan"]["suppliers_used"][0])
    print("before_missing_revision_cost_cents", before_private["plan"]["cost_cents"])
    print("after_recovered_revision_supplier", after_private["plan"]["suppliers_used"][0])
    print("after_recovered_revision_cost_cents", after_private["plan"]["cost_cents"])
    print("one_cent_under_limit_status", under_public.get("status"))
    print("supplier_question_en", ask["en"])
    print("supplier_question_zh", ask["zh"])
    ok = (
        sample.returncode == 0
        and sample_public.get("ok") is True
        and before_code == 0
        and before_private["plan"]["suppliers_used"] == ["fictional-named-rev"]
        and before_private["plan"]["cost_cents"] == 77500
        and after_code == 0
        and after_private["plan"]["suppliers_used"] == ["fictional-low-unit"]
        and after_private["plan"]["cost_cents"] == 72400
        and under_code == 2
        and under_public.get("status") == "infeasible"
        and before_public.get("ok") is True
        and after_public.get("ok") is True
    )
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
