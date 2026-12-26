#!/usr/bin/env python3
"""Gold, negative, recovery, privacy, invoice, and extract checks."""
from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import client
import hardware_compiler as hc
import intent_clear as ic
import metrology_seal as ms
import shipping
from oracle import brute_force, unit_price_sort_cost

SITE = os.environ.get("KIT_SITE")
PY = sys.executable
LEAKS = (
    "fictional-",
    "DM-J4340",
    "ST-3215",
    "STS3215",
    "TEST-DEST",
    "20000",
    "21000",
    "120000",
    "shop-limit",
    "C044",
    "C046",
)


def load_sample():
    return json.loads((ROOT / "sample.json").read_text(encoding="utf-8"))


def public_dump(result):
    return json.dumps(client.public_view(result), sort_keys=True)


class KitTests(unittest.TestCase):
    def test_modules_are_the_original_implementations(self):
        self.assertTrue(hasattr(hc, "compile_packet"))
        self.assertTrue(hasattr(ic, "handle"))
        self.assertTrue(hasattr(ms, "verify_envelope"))
        self.assertTrue(hasattr(shipping, "allocate"))
        src = Path(shipping.__file__).read_text(encoding="utf-8")
        self.assertIn("ortools.sat.python", src)
        self.assertNotIn("highs", src.lower())
        self.assertNotIn("linear_solver", src)

    def test_gold_sample_filters_then_freight_reverses(self):
        packet = load_sample()
        result = client.run_packet(packet)
        self.assertTrue(result["ok"], result.get("status"))
        self.assertTrue(result["feasible"])
        private = result["private"]
        plan = private["plan"]
        accepted_suppliers = {row["supplier"] for row in private["match"]["accepted"]}
        self.assertNotIn("fictional-wrong-suffix", accepted_suppliers)
        self.assertNotIn("fictional-cheap-wrong-rev", accepted_suppliers)
        self.assertNotIn("fictional-unmarked", accepted_suppliers)
        self.assertTrue({"fictional-north", "fictional-east"} <= accepted_suppliers)
        self.assertEqual(plan["suppliers_used"], ["fictional-east"])
        naive_offers = []
        for offer in packet["offers"]:
            for line in offer["lines"]:
                naive_offers.append(
                    {
                        "supplier": offer["supplier"],
                        "sku": client.canonical_sku(line["sku"]),
                        "capacity": line["capacity"],
                        "moq": line["moq"],
                        "unit_cents": line["unit_cents"],
                        "freight_cents": offer["freight_cents"],
                    }
                )
        lines = [{"sku": "DM-J4340P-2EC", "quantity": 2}, {"sku": "DM-J4340-2EC", "quantity": 2}]
        naive_all = unit_price_sort_cost(lines, naive_offers, packet["buyer"]["budget_cents"])
        self.assertIsNotNone(naive_all)
        compatible_naive = unit_price_sort_cost(lines, private["catalog"], packet["buyer"]["budget_cents"])
        self.assertIsNotNone(compatible_naive)
        self.assertLess(plan["cost_cents"], compatible_naive)
        self.assertNotEqual(plan["suppliers_used"], ["fictional-wrong-suffix"])
        best, nodes, exhausted = brute_force(lines, private["catalog"], packet["buyer"]["budget_cents"])
        self.assertTrue(exhausted, nodes)
        self.assertEqual(plan["cost_cents"], best)
        dumped = public_dump(result)
        for leak in LEAKS:
            self.assertNotIn(leak, dumped)
        self.assertNotIn("cost_cents", dumped)
        self.assertNotIn("unit_cents", dumped)

    def test_unmarked_buyer_revision_cannot_pass(self):
        packet = load_sample()
        packet["lines"][0]["revision"] = None
        packet["lines"][1]["revision"] = None
        result = client.run_packet(packet)
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "held")
        self.assertGreaterEqual(result["held_line_count"], 1)
        packet["lines"][0]["revision"] = "V1.1"
        packet["lines"][1]["revision"] = "V1.1"
        recovered = client.run_packet(packet)
        self.assertTrue(recovered["ok"], recovered.get("status"))
        self.assertTrue(recovered["feasible"])

    def test_wrong_suffix_and_c044_c046(self):
        buyer, supplier = ic.gold_c044()
        ic.set_clock(ic._fixture_clock())
        gold = ic.handle("compare", {"buyer_record": buyer, "supplier_record": supplier})
        self.assertEqual(gold["outcome"], "match")
        swapped = dict(supplier)
        swapped["sku"] = "STS3215-C046"
        bad = ic.handle("compare", {"buyer_record": buyer, "supplier_record": swapped})
        self.assertEqual(bad["outcome"], "mismatch")
        compiled = hc.handle("compile", {"example": "so101_leader"})
        self.assertEqual(compiled["solver_handoff"]["eligible_lines"], [])
        self.assertIn("C046", compiled["rfq"]["en"])

    def test_currency_destination_units_budget_required(self):
        packet = load_sample()
        packet["offers"][3]["currency"] = "EUR"
        result = client.run_packet(packet)
        accepted = {row["supplier"] for row in result["private"]["match"]["accepted"]}
        self.assertNotIn("fictional-north", accepted)
        packet = load_sample()
        del packet["buyer"]["budget_name"]
        refused = client.run_packet(packet)
        self.assertEqual(refused["status"], "refused")
        packet = load_sample()
        packet["buyer"]["units"]["torque"] = "kg"
        refused = client.run_packet(packet)
        self.assertEqual(refused["status"], "refused")

    def test_same_sku_split_and_budget(self):
        packet = load_sample()
        packet["offers"] = [
            {
                "supplier": "fictional-split-a",
                "currency": "USD",
                "destination": "TEST-DEST",
                "delivery_terms": "DDP",
                "freight_cents": 100,
                "units": packet["buyer"]["units"],
                "lines": [
                    {"sku": "DM-J4340P-2EC", "joint": "J3", "revision": "V1.1", "unit_cents": 20000, "moq": 1, "capacity": 1, "voltage_v": 24.0, "bus": "can", "mass_mg": 375000},
                    {"sku": "DM-J4340-2EC", "joint": "J4", "revision": "V1.1", "unit_cents": 20000, "moq": 1, "capacity": 1, "voltage_v": 24.0, "bus": "can", "mass_mg": 362000},
                ],
            },
            {
                "supplier": "fictional-split-b",
                "currency": "USD",
                "destination": "TEST-DEST",
                "delivery_terms": "DDP",
                "freight_cents": 100,
                "units": packet["buyer"]["units"],
                "lines": [
                    {"sku": "DM-J4340P-2EC", "joint": "J3", "revision": "V1.1", "unit_cents": 20100, "moq": 1, "capacity": 1, "voltage_v": 24.0, "bus": "can", "mass_mg": 375000},
                    {"sku": "DM-J4340-2EC", "joint": "J4", "revision": "V1.1", "unit_cents": 20100, "moq": 1, "capacity": 1, "voltage_v": 24.0, "bus": "can", "mass_mg": 362000},
                ],
            },
        ]
        result = client.run_packet(packet)
        self.assertTrue(result["feasible"], result["private"].get("plan"))
        plan = result["private"]["plan"]
        self.assertEqual(sorted(plan["suppliers_used"]), ["fictional-split-a", "fictional-split-b"])
        self.assertEqual(plan["freight_cents"], 200)
        packet["buyer"]["budget_cents"] = 100
        tight = client.run_packet(packet)
        self.assertFalse(tight["feasible"])
        self.assertFalse(tight.get("within_budget"))

    def test_invoice_gold_bad_and_recovery(self):
        packet = load_sample()
        result = client.run_packet(packet)
        plan = dict(result["private"]["plan"])
        plan["currency"] = packet["buyer"]["currency"]
        plan["destination"] = packet["buyer"]["destination"]
        plan["delivery_terms"] = packet["buyer"]["delivery_terms"]
        invoice = {
            "currency": "USD",
            "destination": "TEST-DEST",
            "delivery_terms": "DDP",
            "lines": [
                {
                    "supplier": row["supplier"],
                    "sku": row["sku"],
                    "quantity": row["quantity"],
                    "unit_cents": row["unit_cents"],
                }
                for row in plan["allocations"]
            ],
            "freight": [
                {"supplier": supplier, "freight_cents": plan["freight_cents"]} for supplier in plan["suppliers_used"]
            ],
            "goods_cents": plan["goods_cents"],
            "freight_cents": plan["freight_cents"],
            "total_cents": plan["cost_cents"],
        }
        good = client.check_invoice(plan, invoice, packet["buyer"]["budget_cents"])
        self.assertTrue(good["ok"], good)
        bad = copy.deepcopy(invoice)
        bad["freight"].append({"supplier": plan["suppliers_used"][0], "freight_cents": 800})
        bad["freight_cents"] = plan["freight_cents"] + 800
        bad["total_cents"] = plan["cost_cents"] + 800
        refused = client.check_invoice(plan, bad, packet["buyer"]["budget_cents"])
        self.assertFalse(refused["ok"])
        recovered = client.check_invoice(plan, invoice, packet["buyer"]["budget_cents"])
        self.assertTrue(recovered["ok"])
        packet["invoice"] = bad
        run_bad = client.run_packet(packet)
        self.assertEqual(run_bad["status"], "invoice_rejected")
        self.assertFalse(run_bad["invoice_ok"])

    def test_unverified_authority_and_recovery(self):
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        import base64

        key = Ed25519PrivateKey.generate()
        priv = key.private_bytes_raw()
        pub = key.public_key().public_bytes_raw()
        manifest = ms.specimen()
        manifest["marking"] = ms.MARKING_TEST
        manifest["issuer"] = {"id": "TEST-ISSUER-KIT", "kid": "TEST-KID-KIT", "role": "dossier-issuer"}
        env = ms.sign_canonical(manifest, priv)
        fresh = [{"id": s["id"], "url": s["url"], "sha256": s["sha256"]} for s in manifest["sources"]]
        packet = load_sample()
        packet["envelope"] = env
        packet["trusted_keys"] = []
        packet["fresh_pins"] = fresh
        denied = client.run_packet(packet)
        self.assertEqual(denied["status"], "evidence_rejected")
        packet["trusted_keys"] = [
            {
                "kid": "TEST-KID-KIT",
                "issuer_id": "TEST-ISSUER-KIT",
                "public_key_b64": base64.b64encode(pub).decode("ascii"),
            }
        ]
        recovered = client.run_packet(packet)
        self.assertTrue(recovered["evidence_ok"])
        self.assertTrue(recovered["ok"])
        other = Ed25519PrivateKey.generate()
        packet["trusted_keys"] = [
            {
                "kid": "TEST-KID-KIT",
                "issuer_id": "TEST-ISSUER-KIT",
                "public_key_b64": base64.b64encode(other.public_key().public_bytes_raw()).decode("ascii"),
            }
        ]
        swapped = client.run_packet(packet)
        self.assertEqual(swapped["status"], "evidence_rejected")
        self.assertEqual(len(priv), 32)

    def test_consent_required_for_private_disclosure(self):
        ic.reset_local_state()
        ic.set_clock(ic._fixture_clock())
        buyer, supplier = ic.gold_c044()
        pair = ic.open_local_pair()
        bcard = ic.make_card(buyer)
        scard = ic.make_card(supplier)
        ic.bind_pair_cards(pair, bcard["card_id"], scard["card_id"])
        digest = ic.pair_content_digest(pair)
        expiry = ic._fixture_clock() + 600
        nonce = "kit-nonce"
        ic.handle(
            "consent",
            {
                "pair": pair,
                "revision": 1,
                "content_digest": digest,
                "expiry": expiry,
                "nonce": nonce,
                "mac": ic.make_consent_mac(pair, "buyer", 1, digest, expiry, nonce),
            },
        )
        denied = client.disclose(pair, nonce)
        self.assertFalse(denied["ok"])
        ic.handle(
            "consent",
            {
                "pair": pair,
                "revision": 1,
                "content_digest": digest,
                "expiry": expiry,
                "nonce": nonce,
                "mac": ic.make_consent_mac(pair, "supplier", 1, digest, expiry, nonce),
            },
        )
        revealed = client.disclose(pair, nonce)
        self.assertTrue(revealed["ok"])
        public = json.dumps({k: v for k, v in revealed.items() if k != "private"})
        self.assertNotIn("STS3215", public)

    def test_cli_public_stream_and_fresh_extract(self):
        env = os.environ.copy()
        extra = str(ROOT)
        if SITE:
            extra = SITE + os.pathsep + extra
        env["PYTHONPATH"] = extra + os.pathsep + env.get("PYTHONPATH", "")
        with tempfile.TemporaryDirectory(prefix="kit-extract-") as tmp:
            dest = Path(tmp)
            for name in (
                "client.py",
                "intent_clear.py",
                "hardware_compiler.py",
                "metrology_seal.py",
                "shipping.py",
                "oracle.py",
                "sample.json",
                "schema.json",
                "README.md",
                "requirements.txt",
            ):
                dest.joinpath(name).write_bytes((ROOT / name).read_bytes())
            proc = subprocess.run(
                [PY, "-B", "client.py", "run", "--input", "sample.json"],
                cwd=dest,
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            body = json.loads(proc.stdout)
            self.assertTrue(body["ok"])
            self.assertEqual(set(body), set(client.PUBLIC_KEYS))
            for leak in LEAKS:
                self.assertNotIn(leak, proc.stdout)
            self.assertNotIn("private", proc.stdout)

    def test_original_matcher_selftest(self):
        result = ic._selftest()
        self.assertTrue(result["ok"], result)

    def _cli_env(self):
        env = os.environ.copy()
        extra = str(ROOT)
        if SITE:
            extra = SITE + os.pathsep + extra
        env["PYTHONPATH"] = extra + os.pathsep + env.get("PYTHONPATH", "")
        return env

    def _assert_public_clean(self, text):
        for leak in LEAKS + ("V1.0", "V1.1", "USD", "DDP"):
            self.assertNotIn(leak, text)

    def test_public_hold_refuse_and_infeasible_hide_raw_terms(self):
        env = self._cli_env()
        packet = load_sample()
        packet["lines"][0]["revision"] = None
        packet["lines"][1]["revision"] = None
        with tempfile.TemporaryDirectory(prefix="kit-hold-") as tmp:
            path = Path(tmp) / "hold.json"
            path.write_text(json.dumps(packet), encoding="utf-8")
            proc = subprocess.run(
                [PY, "-B", "client.py", "run", "--input", str(path)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
        self.assertEqual(proc.returncode, 2)
        body = json.loads(proc.stdout)
        self.assertEqual(body["status"], "held")
        self._assert_public_clean(proc.stdout + proc.stderr)

        packet = load_sample()
        packet["lines"][0]["sku"] = "DM-J4340-2EC"
        packet["lines"][1]["sku"] = "DM-J4340P-2EC"
        with tempfile.TemporaryDirectory(prefix="kit-swap-") as tmp:
            path = Path(tmp) / "swap.json"
            path.write_text(json.dumps(packet), encoding="utf-8")
            proc = subprocess.run(
                [PY, "-B", "client.py", "run", "--input", str(path)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(json.loads(proc.stdout)["status"], "refused")
        self._assert_public_clean(proc.stdout + proc.stderr)

        packet = load_sample()
        packet["buyer"]["budget_cents"] = 84799
        result = client.run_packet(packet)
        self.assertFalse(result["ok"])
        self.assertFalse(result["feasible"])
        self.assertEqual(result["status"], "infeasible")
        dumped = public_dump(result)
        self._assert_public_clean(dumped)
        recovered = load_sample()
        recovered["buyer"]["budget_cents"] = 84800
        again = client.run_packet(recovered)
        self.assertTrue(again["ok"], again.get("status"))
        self.assertEqual(again["private"]["plan"]["cost_cents"], 84800)

    def test_private_out_exclusive_0600_and_preserve(self):
        env = self._cli_env()
        with tempfile.TemporaryDirectory(prefix="kit-priv-") as tmp:
            dest = Path(tmp) / "plan.private.json"
            proc = subprocess.run(
                [PY, "-B", "client.py", "run", "--input", str(ROOT / "sample.json"), "--private-out", str(dest)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            self.assertTrue(dest.is_file())
            self.assertEqual(dest.stat().st_mode & 0o777, 0o600)
            private = json.loads(dest.read_text(encoding="utf-8"))
            self.assertTrue(private["plan"]["feasible"])
            self.assertEqual(private["plan"]["suppliers_used"], ["fictional-east"])
            self._assert_public_clean(proc.stdout)
            dest.write_text("PREEXISTING-PRIVATE-TOKEN\n", encoding="utf-8")
            os.chmod(dest, 0o600)
            again = subprocess.run(
                [PY, "-B", "client.py", "run", "--input", str(ROOT / "sample.json"), "--private-out", str(dest)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(again.returncode, 2)
            self.assertEqual(dest.read_text(encoding="utf-8"), "PREEXISTING-PRIVATE-TOKEN\n")
            self.assertNotIn("PREEXISTING-PRIVATE-TOKEN", again.stdout + again.stderr)

    def test_exceptions_do_not_copy_private_input(self):
        env = self._cli_env()
        token = "PRIVATE-BOM-TOKEN-ZZZ"
        with tempfile.TemporaryDirectory(prefix="kit-exc-") as tmp:
            missing = Path(tmp) / f"{token}.json"
            proc = subprocess.run(
                [PY, "-B", "client.py", "run", "--input", str(missing)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(proc.returncode, 2)
            self.assertNotIn(token, proc.stdout + proc.stderr)
            self.assertNotIn("Traceback", proc.stderr)
            bad = Path(tmp) / "bad.json"
            bad.write_text('{"buyer":{"name":"' + token + '"},', encoding="utf-8")
            proc = subprocess.run(
                [PY, "-B", "client.py", "run", "--input", str(bad)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(proc.returncode, 2)
            self.assertNotIn(token, proc.stdout + proc.stderr)
            self.assertNotIn("Traceback", proc.stderr)

    def test_hard_destination_moq_units_and_timeout(self):
        packet = load_sample()
        for offer in packet["offers"]:
            offer["destination"] = "OTHER-DEST"
        refused = client.run_packet(packet)
        self.assertFalse(refused["feasible"])
        self.assertEqual(refused["status"], "no_compatible_offer")

        packet = load_sample()
        packet["offers"][3]["destination"] = "OTHER-DEST"
        kept = client.run_packet(packet)
        self.assertTrue(kept["ok"])
        self.assertEqual(kept["private"]["plan"]["suppliers_used"], ["fictional-east"])

        packet = load_sample()
        for offer in packet["offers"]:
            for line in offer["lines"]:
                line["moq"] = 5
        moq = client.run_packet(packet)
        self.assertFalse(moq["feasible"])

        lines = [{"sku": f"S{k}", "quantity": 8} for k in range(10)]
        offers = []
        for s in range(16):
            for k in range(10):
                offers.append(
                    {
                        "supplier": f"sup{s}",
                        "sku": f"S{k}",
                        "capacity": 3,
                        "moq": 1,
                        "unit_cents": 40 + ((s * 7 + k * 3) % 19),
                        "freight_cents": 15 + s,
                    }
                )
        timed = shipping.allocate(lines, offers, 10**9, time_limit_s=0.001, num_workers=1)
        self.assertEqual(timed["status"], "timeout")
        self.assertFalse(timed["feasible"])
        proved = shipping.allocate(lines, offers, 10**9, time_limit_s=5, num_workers=1)
        self.assertTrue(proved["feasible"])

    def test_split_and_freight_reverse_against_oracle(self):
        packet = load_sample()
        gold = client.run_packet(packet)
        lines = [{"sku": "DM-J4340P-2EC", "quantity": 2}, {"sku": "DM-J4340-2EC", "quantity": 2}]
        best, nodes, exhausted = brute_force(lines, gold["private"]["catalog"], packet["buyer"]["budget_cents"])
        self.assertTrue(exhausted, nodes)
        self.assertEqual(gold["private"]["plan"]["cost_cents"], best)
        self.assertEqual(best, 84800)
        self.assertEqual(gold["private"]["plan"]["freight_cents"], 800)

        packet["offers"] = [
            {
                "supplier": "fictional-split-a",
                "currency": "USD",
                "destination": "TEST-DEST",
                "delivery_terms": "DDP",
                "freight_cents": 100,
                "units": packet["buyer"]["units"],
                "lines": [
                    {"sku": "DM-J4340P-2EC", "joint": "J3", "revision": "V1.1", "unit_cents": 20000, "moq": 1, "capacity": 1, "voltage_v": 24.0, "bus": "can", "mass_mg": 375000},
                    {"sku": "DM-J4340-2EC", "joint": "J4", "revision": "V1.1", "unit_cents": 20000, "moq": 1, "capacity": 1, "voltage_v": 24.0, "bus": "can", "mass_mg": 362000},
                ],
            },
            {
                "supplier": "fictional-split-b",
                "currency": "USD",
                "destination": "TEST-DEST",
                "delivery_terms": "DDP",
                "freight_cents": 100,
                "units": packet["buyer"]["units"],
                "lines": [
                    {"sku": "DM-J4340P-2EC", "joint": "J3", "revision": "V1.1", "unit_cents": 20100, "moq": 1, "capacity": 1, "voltage_v": 24.0, "bus": "can", "mass_mg": 375000},
                    {"sku": "DM-J4340-2EC", "joint": "J4", "revision": "V1.1", "unit_cents": 20100, "moq": 1, "capacity": 1, "voltage_v": 24.0, "bus": "can", "mass_mg": 362000},
                ],
            },
        ]
        split = client.run_packet(packet)
        self.assertTrue(split["feasible"], split.get("status"))
        best, nodes, exhausted = brute_force(lines, split["private"]["catalog"], packet["buyer"]["budget_cents"])
        self.assertTrue(exhausted, nodes)
        self.assertEqual(split["private"]["plan"]["cost_cents"], best)
        self.assertEqual(best, 80400)
        self.assertEqual(sorted(split["private"]["plan"]["suppliers_used"]), ["fictional-split-a", "fictional-split-b"])

    def test_broker_cli_mutual_reveal_and_unilateral_deny(self):
        env = self._cli_env()
        buyer, supplier = ic.gold_c044()
        with tempfile.TemporaryDirectory(prefix="kit-broker-") as tmp:
            root = Path(tmp)
            state = root / "state"
            (root / "buyer.json").write_text(json.dumps(buyer), encoding="utf-8")
            (root / "supplier.json").write_text(json.dumps(supplier), encoding="utf-8")

            def icli(*args):
                proc = subprocess.run(
                    [PY, "-B", "intent_clear.py", "--state", str(state), "--clock", "1767000000", *args],
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                    env=env,
                    check=False,
                )
                return proc

            pair = json.loads(icli("pair-open").stdout)["pair"]
            bcard = json.loads(icli("card", "--record", str(root / "buyer.json"), "--out", str(root / "buyer.card.json")).stdout)["card"]
            scard = json.loads(icli("card", "--record", str(root / "supplier.json"), "--out", str(root / "supplier.card.json")).stdout)["card"]
            self.assertNotIn("STS3215", json.dumps(bcard))
            self.assertNotIn("1400", json.dumps(scard))
            icli("pair-bind", "--pair", pair, "--buyer-card", bcard["card_id"], "--supplier-card", scard["card_id"])
            digest = json.loads(icli("pair-digest", "--pair", pair).stdout)["content_digest"]
            nonce = "kit-cli-nonce"
            expiry = "1767000600"
            denied = icli("reveal", "--pair", pair, "--nonce", nonce)
            self.assertNotEqual(denied.returncode, 0)
            self.assertNotIn("STS3215", denied.stdout)
            buyer_mac = json.loads(
                icli(
                    "consent-mac",
                    "--pair",
                    pair,
                    "--party",
                    "buyer",
                    "--revision",
                    "1",
                    "--digest",
                    digest,
                    "--expiry",
                    expiry,
                    "--nonce",
                    nonce,
                ).stdout
            )["mac"]
            icli(
                "consent",
                "--pair",
                pair,
                "--revision",
                "1",
                "--digest",
                digest,
                "--expiry",
                expiry,
                "--nonce",
                nonce,
                "--mac",
                buyer_mac,
            )
            unilateral = icli("reveal", "--pair", pair, "--nonce", nonce)
            self.assertNotEqual(unilateral.returncode, 0)
            self.assertNotIn("STS3215", unilateral.stdout)
            supplier_mac = json.loads(
                icli(
                    "consent-mac",
                    "--pair",
                    pair,
                    "--party",
                    "supplier",
                    "--revision",
                    "1",
                    "--digest",
                    digest,
                    "--expiry",
                    expiry,
                    "--nonce",
                    nonce,
                ).stdout
            )["mac"]
            icli(
                "consent",
                "--pair",
                pair,
                "--revision",
                "1",
                "--digest",
                digest,
                "--expiry",
                expiry,
                "--nonce",
                nonce,
                "--mac",
                supplier_mac,
            )
            revealed = icli("reveal", "--pair", pair, "--nonce", nonce)
            self.assertEqual(revealed.returncode, 0, revealed.stderr + revealed.stdout)
            body = json.loads(revealed.stdout)
            self.assertTrue(body["ok"])
            self.assertEqual(body["buyer"]["sku"], "STS3215-C044")
            self.assertEqual((state / "state.json").stat().st_mode & 0o777, 0o600)
            self.assertNotIn("buyer_key", revealed.stdout)

    def test_recipient_own_input_and_module_clis(self):
        env = self._cli_env()
        with tempfile.TemporaryDirectory(prefix="kit-own-") as tmp:
            dest = Path(tmp)
            for name in (
                "client.py",
                "intent_clear.py",
                "hardware_compiler.py",
                "metrology_seal.py",
                "shipping.py",
                "oracle.py",
                "sample.json",
                "allocate.sample.json",
                "schema.json",
                "README.md",
                "requirements.txt",
            ):
                dest.joinpath(name).write_bytes((ROOT / name).read_bytes())
            own = json.loads((dest / "sample.json").read_text(encoding="utf-8"))
            own["buyer"]["name"] = "recipient fictional shop"
            (dest / "own.json").write_text(json.dumps(own), encoding="utf-8")
            proc = subprocess.run(
                [PY, "-B", "client.py", "run", "--input", "own.json"],
                cwd=dest,
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            self._assert_public_clean(proc.stdout)
            alloc = subprocess.run(
                [PY, "-B", "shipping.py", "allocate", "--input", "allocate.sample.json"],
                cwd=dest,
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(alloc.returncode, 0, alloc.stderr + alloc.stdout)
            plan = json.loads(alloc.stdout)
            self.assertEqual(plan["cost_cents"], 84800)
            self.assertEqual(plan["suppliers_used"], ["fictional-east"])
            meter = subprocess.run(
                [PY, "-B", "metrology_seal.py", "sample"],
                cwd=dest,
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(meter.returncode, 0, meter.stderr)
            self.assertNotIn("controller", meter.stdout)
            self.assertNotIn("this VM", meter.stdout)
            self.assertIn("dated examples", meter.stdout)

    def test_recipe_self_test_and_missing_own_files(self):
        env = self._cli_env()
        repo = ROOT.parent
        recipe = [
            [PY, "-B", "offline/metrology_seal.py", "self-test"],
        ]
        proc = subprocess.run(
            recipe[0],
            cwd=repo,
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        body = json.loads(proc.stdout)
        self.assertTrue(body["ok"])
        self.assertTrue(body["synthetic"])
        self.assertEqual(body["pinned_signature"], "pass")
        self.assertEqual(body["negative_control"], "fail")
        self.assertIn("TEST FIXTURE ONLY", body["marking"])
        self.assertNotIn("private", proc.stdout.lower())
        missing = subprocess.run(
            [PY, "-B", "offline/metrology_seal.py", "verify", "envelope.json", "--trusted", "pins.json"],
            cwd=repo,
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )
        self.assertEqual(missing.returncode, 2)
        self.assertIn("existing envelope JSON file", missing.stderr)
        with tempfile.TemporaryDirectory(prefix="kit-pins-") as tmp:
            envelope = Path(tmp) / "envelope.json"
            envelope.write_text("{}", encoding="utf-8")
            missing_pins = subprocess.run(
                [PY, "-B", "metrology_seal.py", "verify", str(envelope), "--trusted", "pins.json"],
                cwd=ROOT,
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(missing_pins.returncode, 2)
            self.assertIn("existing trusted pins JSON file", missing_pins.stderr)

    def _dup_j3_v10(self, packet=None):
        packet = copy.deepcopy(packet or load_sample())
        dup = copy.deepcopy(packet["lines"][0])
        dup["revision"] = "V1.0"
        packet["lines"].insert(1, dup)
        return packet

    def test_mixed_revision_same_sku_holds_before_plan(self):
        packet = self._dup_j3_v10()
        result = client.run_packet(packet)
        self.assertFalse(result["ok"])
        self.assertFalse(result["feasible"])
        self.assertEqual(result["status"], "held")
        self.assertGreaterEqual(result["held_line_count"], 1)
        self.assertNotIn("plan", result.get("private") or {})
        dumped = public_dump(result)
        self._assert_public_clean(dumped)
        self.assertNotIn("allocations", dumped)
        self.assertNotIn("cost_cents", dumped)
        reversed_packet = copy.deepcopy(packet)
        reversed_packet["lines"] = list(reversed(reversed_packet["lines"]))
        reversed_packet["offers"] = list(reversed(reversed_packet["offers"]))
        reversed_result = client.run_packet(reversed_packet)
        self.assertEqual(reversed_result["status"], "held")
        self.assertFalse(reversed_result["feasible"])
        recovered = client.run_packet(load_sample())
        self.assertTrue(recovered["ok"], recovered.get("status"))
        self.assertEqual(recovered["private"]["plan"]["cost_cents"], 84800)
        self.assertEqual(recovered["private"]["plan"]["suppliers_used"], ["fictional-east"])

    def test_cli_mixed_revision_hold_and_recovery(self):
        env = self._cli_env()
        packet = self._dup_j3_v10()
        with tempfile.TemporaryDirectory(prefix="kit-mixed-") as tmp:
            path = Path(tmp) / "mixed.json"
            path.write_text(json.dumps(packet), encoding="utf-8")
            proc = subprocess.run(
                [PY, "-B", "client.py", "run", "--input", str(path)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(proc.returncode, 2)
            body = json.loads(proc.stdout)
            self.assertEqual(body["status"], "held")
            self.assertFalse(body["feasible"])
            self._assert_public_clean(proc.stdout + proc.stderr)
            self.assertNotIn("private", proc.stdout)
            recovered = subprocess.run(
                [PY, "-B", "client.py", "run", "--input", str(ROOT / "sample.json"), "--private-out", str(Path(tmp) / "plan.private.json")],
                cwd=ROOT,
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(recovered.returncode, 0, recovered.stderr + recovered.stdout)
            private = json.loads((Path(tmp) / "plan.private.json").read_text(encoding="utf-8"))
            self.assertEqual(private["plan"]["cost_cents"], 84800)

    def test_one_unknown_revision_blocks(self):
        packet = load_sample()
        packet["lines"][0]["revision"] = None
        result = client.run_packet(packet)
        self.assertEqual(result["status"], "held")
        self.assertFalse(result["feasible"])
        self.assertGreaterEqual(result["held_line_count"], 1)
        self.assertNotIn("plan", result.get("private") or {})
        packet["lines"][0]["revision"] = "V1.1"
        recovered = client.run_packet(packet)
        self.assertTrue(recovered["ok"], recovered.get("status"))
        self.assertEqual(recovered["private"]["plan"]["cost_cents"], 84800)

    def test_identical_repeats_are_counted(self):
        packet = load_sample()
        packet["lines"].insert(1, copy.deepcopy(packet["lines"][0]))
        packet["buyer"]["budget_cents"] = 200000
        result = client.run_packet(packet)
        self.assertTrue(result["ok"], result.get("status"))
        plan = result["private"]["plan"]
        j3 = [row for row in plan["allocations"] if row["sku"] == "DM-J4340P-2EC"]
        self.assertEqual(sum(row["quantity"] for row in j3), 4)
        self.assertTrue(all(row.get("revision") == "V1.1" for row in plan["allocations"]))
        self.assertEqual(result["private"]["solver_lines"][0]["quantity"] + result["private"]["solver_lines"][1]["quantity"], 6)

    def test_other_revision_and_sku_siblings(self):
        packet = load_sample()
        packet["lines"][0]["revision"] = "V1.0"
        packet["lines"][1]["revision"] = "V1.0"
        result = client.run_packet(packet)
        self.assertTrue(result["feasible"], result.get("status"))
        self.assertEqual(result["private"]["plan"]["suppliers_used"], ["fictional-cheap-wrong-rev"])
        self.assertTrue(all(row.get("revision") == "V1.0" for row in result["private"]["plan"]["allocations"]))
        swapped = load_sample()
        swapped["lines"][0]["sku"] = "DM-J4340-2EC"
        swapped["lines"][1]["sku"] = "DM-J4340P-2EC"
        refused = client.run_packet(swapped)
        self.assertEqual(refused["status"], "refused")

    def test_voltage_and_torque_mismatch_reject_offer(self):
        packet = load_sample()
        packet["offers"][4]["lines"][0]["voltage_v"] = 12.0
        voltage = client.run_packet(packet)
        accepted = {(row["supplier"], row["sku"]) for row in voltage["private"]["match"]["accepted"]}
        self.assertNotIn(("fictional-east", "DM-J4340P-2EC"), accepted)
        self.assertTrue(voltage["feasible"])
        packet = load_sample()
        packet["offers"][4]["lines"][0]["torque_mnm"] = 9000
        torque = client.run_packet(packet)
        accepted = {(row["supplier"], row["sku"]) for row in torque["private"]["match"]["accepted"]}
        self.assertNotIn(("fictional-east", "DM-J4340P-2EC"), accepted)
        self.assertTrue(torque["feasible"])
        self.assertEqual(torque["private"]["plan"]["cost_cents"], 89000)

    def test_identical_offer_rows_once_and_conflict_holds(self):
        packet = load_sample()
        east = packet["offers"][4]
        east["lines"].append(copy.deepcopy(east["lines"][0]))
        same = client.run_packet(packet)
        self.assertTrue(same["ok"], same.get("status"))
        self.assertEqual(same["private"]["plan"]["cost_cents"], 84800)
        conflict = load_sample()
        bad = copy.deepcopy(conflict["offers"][4]["lines"][0])
        bad["unit_cents"] = 100
        conflict["offers"][4]["lines"].append(bad)
        held = client.run_packet(conflict)
        self.assertEqual(held["status"], "held")
        self.assertFalse(held["feasible"])
        self.assertNotIn("plan", held.get("private") or {})
        recovered = client.run_packet(load_sample())
        self.assertEqual(recovered["private"]["plan"]["cost_cents"], 84800)

    def test_invalid_offer_does_not_block_eligible(self):
        packet = load_sample()
        packet["offers"][3]["destination"] = "OTHER-DEST"
        result = client.run_packet(packet)
        self.assertTrue(result["ok"], result.get("status"))
        self.assertEqual(result["private"]["plan"]["suppliers_used"], ["fictional-east"])
        self.assertEqual(result["private"]["plan"]["cost_cents"], 84800)

    def test_invoice_preserves_revision_and_rejects_mismatch(self):
        packet = load_sample()
        result = client.run_packet(packet)
        plan = dict(result["private"]["plan"])
        plan["currency"] = packet["buyer"]["currency"]
        plan["destination"] = packet["buyer"]["destination"]
        plan["delivery_terms"] = packet["buyer"]["delivery_terms"]
        invoice = {
            "currency": "USD",
            "destination": "TEST-DEST",
            "delivery_terms": "DDP",
            "lines": [
                {
                    "supplier": row["supplier"],
                    "sku": row["sku"],
                    "revision": row.get("revision"),
                    "quantity": row["quantity"],
                    "unit_cents": row["unit_cents"],
                }
                for row in plan["allocations"]
            ],
            "freight": [
                {"supplier": supplier, "freight_cents": plan["freight_cents"]} for supplier in plan["suppliers_used"]
            ],
            "goods_cents": plan["goods_cents"],
            "freight_cents": plan["freight_cents"],
            "total_cents": plan["cost_cents"],
        }
        good = client.check_invoice(plan, invoice, packet["buyer"]["budget_cents"])
        self.assertTrue(good["ok"], good)
        bad = copy.deepcopy(invoice)
        bad["lines"][0]["revision"] = "V1.0"
        refused = client.check_invoice(plan, bad, packet["buyer"]["budget_cents"])
        self.assertFalse(refused["ok"])
        recovered = client.check_invoice(plan, invoice, packet["buyer"]["budget_cents"])
        self.assertTrue(recovered["ok"])

    def test_multi_vendor_freight_once_still_holds(self):
        packet = load_sample()
        packet["offers"] = [
            {
                "supplier": "fictional-split-a",
                "currency": "USD",
                "destination": "TEST-DEST",
                "delivery_terms": "DDP",
                "freight_cents": 100,
                "units": packet["buyer"]["units"],
                "lines": [
                    {"sku": "DM-J4340P-2EC", "joint": "J3", "revision": "V1.1", "unit_cents": 20000, "moq": 1, "capacity": 1, "voltage_v": 24.0, "bus": "can", "mass_mg": 375000},
                    {"sku": "DM-J4340-2EC", "joint": "J4", "revision": "V1.1", "unit_cents": 20000, "moq": 1, "capacity": 1, "voltage_v": 24.0, "bus": "can", "mass_mg": 362000},
                ],
            },
            {
                "supplier": "fictional-split-b",
                "currency": "USD",
                "destination": "TEST-DEST",
                "delivery_terms": "DDP",
                "freight_cents": 100,
                "units": packet["buyer"]["units"],
                "lines": [
                    {"sku": "DM-J4340P-2EC", "joint": "J3", "revision": "V1.1", "unit_cents": 20100, "moq": 1, "capacity": 1, "voltage_v": 24.0, "bus": "can", "mass_mg": 375000},
                    {"sku": "DM-J4340-2EC", "joint": "J4", "revision": "V1.1", "unit_cents": 20100, "moq": 1, "capacity": 1, "voltage_v": 24.0, "bus": "can", "mass_mg": 362000},
                ],
            },
        ]
        result = client.run_packet(packet)
        self.assertTrue(result["feasible"], result.get("status"))
        self.assertEqual(result["private"]["plan"]["freight_cents"], 200)
        self.assertEqual(sorted(result["private"]["plan"]["suppliers_used"]), ["fictional-split-a", "fictional-split-b"])

    def test_named_ratio_mismatch_and_mixed_ratio_hold(self):
        packet = load_sample()
        packet["lines"][0]["ratio"] = "36:1"
        held = client.run_packet(packet)
        self.assertEqual(held["status"], "held")
        self.assertFalse(held["feasible"])
        self.assertNotIn("plan", held.get("private") or {})
        mixed = load_sample()
        extra = copy.deepcopy(mixed["lines"][0])
        extra["ratio"] = "36:1"
        mixed["lines"].insert(1, extra)
        mixed["buyer"]["budget_cents"] = 200000
        mixed_held = client.run_packet(mixed)
        self.assertEqual(mixed_held["status"], "held")
        self.assertFalse(mixed_held["feasible"])
        self.assertNotIn("plan", mixed_held.get("private") or {})
        reversed_packet = copy.deepcopy(mixed)
        reversed_packet["lines"] = list(reversed(reversed_packet["lines"]))
        self.assertEqual(client.run_packet(reversed_packet)["status"], "held")
        alias = load_sample()
        alias["lines"][0]["ratio"] = "40/1"
        recovered = client.run_packet(alias)
        self.assertTrue(recovered["ok"], recovered.get("status"))
        self.assertEqual(recovered["private"]["plan"]["cost_cents"], 84800)
        gold = client.run_packet(load_sample())
        self.assertEqual(gold["private"]["plan"]["allocations"][0]["ratio"], "40:1")


if __name__ == "__main__":
    unittest.main(verbosity=2)
