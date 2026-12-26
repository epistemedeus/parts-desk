#!/usr/bin/env python3
"""Supplier-neutral private constraint matcher.

Local compare of buyer and supplier records. Public cards hide values with a
fresh per-record salt. Reveal needs both consents in an authenticated context.
Standard library only.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import math
import secrets
import sys
import time
from typing import Any

SCHEMA = "pilot.intent_clear.v0"
OUTCOMES = ("match", "need_evidence", "mismatch")
REASON_GROUPS = (
    "identity",
    "spec",
    "quantity",
    "evidence",
    "commercial",
    "freshness",
    "malformed",
    "consent",
)
BUYER_FIELDS = (
    "sku",
    "torque_mnm",
    "voltage_mv",
    "mass_mg",
    "bus",
    "quantity",
    "gsxt_required",
    "ddp_target_cents",
    "currency",
    "destination",
    "revision",
    "observed_at",
    "expires_at",
)
SUPPLIER_FIELDS = (
    "sku",
    "torque_mnm",
    "voltage_mv",
    "mass_mg",
    "bus",
    "moq",
    "capacity",
    "gsxt_verified",
    "unit_cents",
    "freight_cents",
    "currency",
    "destination",
    "revision",
    "observed_at",
    "expires_at",
)
COMMIT_FIELDS = (
    "sku",
    "torque_mnm",
    "voltage_mv",
    "mass_mg",
    "bus",
    "quantity",
    "moq",
    "capacity",
    "gsxt_required",
    "gsxt_verified",
    "gsxt_evidence",
    "ddp_target_cents",
    "unit_cents",
    "freight_cents",
    "currency",
    "destination",
    "revision",
    "catalog_revision",
    "business_unit",
    "gsxt_subject",
    "observed_at",
    "expires_at",
)
UNKNOWN_TOKENS = frozenset({"", "unknown", "absent", "stale", "none", "null"})
IDENTITY_KEYS = frozenset(
    {
        "party",
        "role",
        "as",
        "identity",
        "authenticated",
        "buyer",
        "supplier",
        "who",
        "actor",
        "side",
    }
)

_STATE: dict[str, Any] = {
    "pairs": {},
    "cards": {},
    "clock": None,
    "dir": None,
}
KNOWN_SKUS = (
    "STS3215-C044",
    "STS3215-C046",
    "DM-J4340P-2EC",
    "DM-J4340-2EC",
)
TORQUE_UNITS = frozenset({"mnm", "mn.m", "mn·m"})


class _Reject(Exception):
    def __init__(self, group: str, outcome: str = "mismatch"):
        super().__init__(group)
        self.group = group
        self.outcome = outcome


def reset_local_state() -> None:
    _STATE["pairs"] = {}
    _STATE["cards"] = {}
    _STATE["clock"] = None
    if _STATE.get("dir"):
        _save_state()


def set_state_dir(path: str | None) -> None:
    _STATE["dir"] = path
    if path:
        _load_state()


def _hex(data: bytes) -> str:
    return data.hex()


def _unhex(text: str) -> bytes:
    return bytes.fromhex(text)


def _save_state() -> None:
    directory = _STATE.get("dir")
    if not directory:
        return
    import os
    from pathlib import Path

    root = Path(directory)
    root.mkdir(parents=True, exist_ok=True)
    cards = {}
    for card_id, row in _STATE["cards"].items():
        cards[card_id] = {
            "salt": _hex(row["salt"]),
            "record": row["record"],
            "public": row["public"],
        }
    pairs = {}
    for pair_id, row in _STATE["pairs"].items():
        pairs[pair_id] = {
            "buyer_key": _hex(row["buyer_key"]),
            "supplier_key": _hex(row["supplier_key"]),
            "buyer_card": row["buyer_card"],
            "supplier_card": row["supplier_card"],
            "consents": row["consents"],
            "used_nonces": sorted(row["used_nonces"]),
            "revealed": row["revealed"],
        }
    payload = {"cards": cards, "pairs": pairs}
    tmp = root / "state.json.tmp"
    dest = root / "state.json"
    tmp.write_text(_canonical(payload), encoding="utf-8")
    os.replace(tmp, dest)
    try:
        os.chmod(dest, 0o600)
    except OSError:
        pass


def _load_state() -> None:
    from pathlib import Path

    directory = _STATE.get("dir")
    if not directory:
        return
    path = Path(directory) / "state.json"
    if not path.is_file():
        _STATE["pairs"] = {}
        _STATE["cards"] = {}
        return
    payload = json.loads(path.read_text(encoding="utf-8"))
    cards = {}
    for card_id, row in (payload.get("cards") or {}).items():
        cards[card_id] = {
            "salt": _unhex(row["salt"]),
            "record": row["record"],
            "public": row["public"],
        }
    pairs = {}
    for pair_id, row in (payload.get("pairs") or {}).items():
        pairs[pair_id] = {
            "buyer_key": _unhex(row["buyer_key"]),
            "supplier_key": _unhex(row["supplier_key"]),
            "buyer_card": row["buyer_card"],
            "supplier_card": row["supplier_card"],
            "consents": row.get("consents") or {},
            "used_nonces": set(row.get("used_nonces") or []),
            "revealed": bool(row.get("revealed")),
        }
    _STATE["cards"] = cards
    _STATE["pairs"] = pairs


def set_clock(now: int | None) -> None:
    _STATE["clock"] = now


def _now() -> int:
    clock = _STATE["clock"]
    if clock is None:
        return int(time.time())
    return int(clock)


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _hmac_hex(key: bytes, data: bytes) -> str:
    return hmac.new(key, data, hashlib.sha256).hexdigest()


def _receipt(operation: str, body: dict[str, Any]) -> dict[str, Any]:
    out = {
        "schema": SCHEMA,
        "operation": operation,
        "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(_now())),
    }
    out.update(body)
    return out


def _public_fail(operation: str, group: str, outcome: str = "mismatch") -> dict[str, Any]:
    if group not in REASON_GROUPS:
        group = "malformed"
    if outcome not in OUTCOMES:
        outcome = "mismatch"
    return _receipt(
        operation,
        {"ok": False, "outcome": outcome, "reasons": [group]},
    )


def _is_unknown(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str) and value.strip().lower() in UNKNOWN_TOKENS:
        return True
    return False


def _as_int(value: Any, *, allow_zero: bool = True) -> int:
    if isinstance(value, bool) or isinstance(value, float):
        if isinstance(value, float) and not math.isfinite(value):
            raise _Reject("malformed")
        raise _Reject("malformed")
    if isinstance(value, str):
        text = value.strip()
        if text.lower() in UNKNOWN_TOKENS or text.lower() in {"nan", "inf", "+inf", "-inf", "infinity"}:
            raise _Reject("malformed")
        raise _Reject("malformed")
    if not isinstance(value, int):
        raise _Reject("malformed")
    if value < 0 or (value == 0 and not allow_zero):
        raise _Reject("malformed")
    return value


def _as_sku(value: Any) -> str:
    if not isinstance(value, str):
        raise _Reject("malformed")
    if value != value.strip() or not value or _is_unknown(value):
        raise _Reject("identity", "need_evidence")
    if any(ord(ch) < 32 for ch in value):
        raise _Reject("malformed")
    return value


def _as_token(value: Any, group: str) -> str:
    if not isinstance(value, str):
        raise _Reject("malformed")
    if value != value.strip() or not value:
        raise _Reject("malformed")
    if _is_unknown(value):
        raise _Reject(group, "need_evidence")
    return value


def _as_currency(value: Any) -> str:
    token = _as_token(value, "commercial")
    if len(token) != 3 or not token.isalpha() or token != token.upper():
        raise _Reject("malformed")
    return token


def _as_bool(value: Any) -> bool:
    if not isinstance(value, bool):
        raise _Reject("malformed")
    return value


def _fresh(record: dict[str, Any], now: int) -> None:
    observed = record.get("observed_at")
    expires = record.get("expires_at")
    if _is_unknown(observed) or _is_unknown(expires):
        raise _Reject("freshness", "need_evidence")
    observed_i = _as_int(observed)
    expires_i = _as_int(expires)
    if expires_i <= observed_i:
        raise _Reject("malformed")
    if now < observed_i or now > expires_i:
        raise _Reject("freshness", "need_evidence")
    revision = record.get("revision")
    if _is_unknown(revision):
        raise _Reject("freshness", "need_evidence")
    _as_int(revision, allow_zero=False)


def _need(record: dict[str, Any], field: str, group: str) -> Any:
    if field not in record or _is_unknown(record.get(field)):
        raise _Reject(group, "need_evidence")
    return record.get(field)


def _optional_token(record: dict[str, Any], field: str, group: str) -> str | None:
    if field not in record or record.get(field) is None:
        return None
    return _as_token(record.get(field), group)


def _optional_torque_unit(record: dict[str, Any]) -> str | None:
    if "torque_nm" in record or "torque_kgcm" in record or "torque_kgf_cm" in record:
        raise _Reject("malformed")
    units = record.get("units")
    value = record.get("torque_unit")
    if isinstance(units, dict) and "torque" in units:
        value = units.get("torque")
    if value is None:
        return None
    if not isinstance(value, str) or value.strip().lower() not in TORQUE_UNITS:
        raise _Reject("malformed")
    return "mnm"


def _check_gsxt_binding(sku: str, evidence: Any, subject: Any) -> None:
    if subject is not None and not _is_unknown(subject):
        if not isinstance(subject, str) or subject != sku:
            raise _Reject("evidence", "mismatch")
    if not isinstance(evidence, str):
        raise _Reject("evidence", "need_evidence")
    mentioned = [token for token in KNOWN_SKUS if token in evidence]
    if mentioned and sku not in mentioned:
        raise _Reject("evidence", "mismatch")
    if mentioned and any(token != sku for token in mentioned):
        raise _Reject("evidence", "mismatch")


def _validate_buyer(raw: Any, now: int) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise _Reject("malformed")
    _fresh(raw, now)
    buyer = {
        "sku": _as_sku(_need(raw, "sku", "identity")),
        "torque_mnm": _as_int(_need(raw, "torque_mnm", "spec"), allow_zero=False),
        "voltage_mv": _as_int(_need(raw, "voltage_mv", "spec"), allow_zero=False),
        "mass_mg": _as_int(_need(raw, "mass_mg", "spec"), allow_zero=False),
        "bus": _as_token(_need(raw, "bus", "spec"), "spec"),
        "quantity": _as_int(_need(raw, "quantity", "quantity"), allow_zero=False),
        "gsxt_required": _as_bool(_need(raw, "gsxt_required", "evidence")),
        "ddp_target_cents": _as_int(_need(raw, "ddp_target_cents", "commercial")),
        "currency": _as_currency(_need(raw, "currency", "commercial")),
        "destination": _as_token(_need(raw, "destination", "commercial"), "commercial"),
        "revision": _as_int(raw["revision"], allow_zero=False),
        "observed_at": _as_int(raw["observed_at"]),
        "expires_at": _as_int(raw["expires_at"]),
        "catalog_revision": _optional_token(raw, "catalog_revision", "spec"),
        "business_unit": _optional_token(raw, "business_unit", "commercial"),
        "torque_unit": _optional_torque_unit(raw),
    }
    return buyer


def _gsxt_state(raw: dict[str, Any]) -> tuple[str, Any]:
    if "gsxt_verified" not in raw or _is_unknown(raw.get("gsxt_verified")):
        return "unknown", raw.get("gsxt_evidence")
    value = raw.get("gsxt_verified")
    if value is False:
        return "false", raw.get("gsxt_evidence")
    if value is True:
        evidence = raw.get("gsxt_evidence")
        if _is_unknown(evidence) or not isinstance(evidence, str) or not evidence.strip():
            return "unknown", evidence
        return "true", evidence
    raise _Reject("malformed")


def _validate_supplier(raw: Any, now: int) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise _Reject("malformed")
    _fresh(raw, now)
    gsxt_state, evidence = _gsxt_state(raw)
    supplier = {
        "sku": _as_sku(_need(raw, "sku", "identity")),
        "torque_mnm": _as_int(_need(raw, "torque_mnm", "spec"), allow_zero=False),
        "voltage_mv": _as_int(_need(raw, "voltage_mv", "spec"), allow_zero=False),
        "mass_mg": _as_int(_need(raw, "mass_mg", "spec"), allow_zero=False),
        "bus": _as_token(_need(raw, "bus", "spec"), "spec"),
        "moq": _as_int(_need(raw, "moq", "quantity"), allow_zero=False),
        "capacity": _as_int(_need(raw, "capacity", "quantity"), allow_zero=False),
        "gsxt_state": gsxt_state,
        "gsxt_evidence": evidence,
        "unit_cents": _as_int(_need(raw, "unit_cents", "commercial"), allow_zero=False),
        "freight_cents": _as_int(_need(raw, "freight_cents", "commercial")),
        "currency": _as_currency(_need(raw, "currency", "commercial")),
        "destination": _as_token(_need(raw, "destination", "commercial"), "commercial"),
        "revision": _as_int(raw["revision"], allow_zero=False),
        "observed_at": _as_int(raw["observed_at"]),
        "expires_at": _as_int(raw["expires_at"]),
        "catalog_revision": _optional_token(raw, "catalog_revision", "spec"),
        "business_unit": _optional_token(raw, "business_unit", "commercial"),
        "torque_unit": _optional_torque_unit(raw),
        "gsxt_subject": raw.get("gsxt_subject"),
    }
    if supplier["capacity"] < supplier["moq"]:
        raise _Reject("malformed")
    if supplier["gsxt_state"] == "true":
        _check_gsxt_binding(supplier["sku"], supplier["gsxt_evidence"], supplier["gsxt_subject"])
    return supplier


def _compare_records(buyer_raw: Any, supplier_raw: Any, now: int) -> dict[str, Any]:
    reasons: list[str] = []
    outcome = "match"
    buyer = None
    supplier = None
    try:
        buyer = _validate_buyer(buyer_raw, now)
    except _Reject as exc:
        reasons.append(exc.group)
        outcome = exc.outcome
    try:
        supplier = _validate_supplier(supplier_raw, now)
    except _Reject as exc:
        if exc.group not in reasons:
            reasons.append(exc.group)
        if exc.outcome == "mismatch" or outcome == "match":
            outcome = exc.outcome if outcome != "mismatch" else "mismatch"
        if outcome == "need_evidence" and exc.outcome == "mismatch":
            outcome = "mismatch"
    if buyer is None or supplier is None:
        if not reasons:
            reasons = ["malformed"]
            outcome = "mismatch"
        return {"outcome": outcome, "reasons": reasons}

    def note(group: str, kind: str) -> None:
        nonlocal outcome
        if group not in reasons:
            reasons.append(group)
        if kind == "mismatch":
            outcome = "mismatch"
        elif outcome == "match":
            outcome = "need_evidence"

    if buyer["sku"] != supplier["sku"]:
        note("identity", "mismatch")
    if buyer["revision"] != supplier["revision"]:
        note("freshness", "mismatch")
    if buyer["catalog_revision"] or supplier["catalog_revision"]:
        if not buyer["catalog_revision"] or not supplier["catalog_revision"]:
            note("spec", "need_evidence")
        elif buyer["catalog_revision"] != supplier["catalog_revision"]:
            note("spec", "mismatch")
        elif buyer["torque_mnm"] != supplier["torque_mnm"]:
            note("spec", "mismatch")
    if buyer["business_unit"] or supplier["business_unit"]:
        if not buyer["business_unit"] or not supplier["business_unit"]:
            note("commercial", "need_evidence")
        elif buyer["business_unit"] != supplier["business_unit"]:
            note("commercial", "mismatch")
    if buyer["torque_unit"] and supplier["torque_unit"] and buyer["torque_unit"] != supplier["torque_unit"]:
        note("spec", "mismatch")
    if buyer["voltage_mv"] != supplier["voltage_mv"]:
        note("spec", "mismatch")
    elif supplier["torque_mnm"] < buyer["torque_mnm"]:
        note("spec", "mismatch")
    if supplier["mass_mg"] > buyer["mass_mg"]:
        note("spec", "mismatch")
    if buyer["bus"] != supplier["bus"]:
        note("spec", "mismatch")
    if buyer["quantity"] < supplier["moq"] or buyer["quantity"] > supplier["capacity"]:
        note("quantity", "mismatch")
    if buyer["currency"] != supplier["currency"] or buyer["destination"] != supplier["destination"]:
        note("commercial", "mismatch")
    else:
        landed = supplier["unit_cents"] * buyer["quantity"] + supplier["freight_cents"]
        if landed > buyer["ddp_target_cents"]:
            note("commercial", "mismatch")
    if buyer["gsxt_required"]:
        if supplier["gsxt_state"] == "false":
            note("evidence", "mismatch")
        elif supplier["gsxt_state"] != "true":
            note("evidence", "need_evidence")
    if outcome == "match":
        reasons = []
    return {"outcome": outcome, "reasons": reasons}


def _fixture_clock() -> int:
    return 1_767_000_000


def _base_window() -> dict[str, int]:
    now = _fixture_clock()
    return {"revision": 1, "observed_at": now - 60, "expires_at": now + 3600}


def gold_c044() -> tuple[dict[str, Any], dict[str, Any]]:
    window = _base_window()
    buyer = {
        "sku": "STS3215-C044",
        "torque_mnm": 800,
        "voltage_mv": 7400,
        "mass_mg": 60000,
        "bus": "ttl-half-duplex",
        "quantity": 2,
        "gsxt_required": True,
        "ddp_target_cents": 5000,
        "currency": "USD",
        "destination": "US-WA",
        **window,
    }
    supplier = {
        "sku": "STS3215-C044",
        "torque_mnm": 820,
        "voltage_mv": 7400,
        "mass_mg": 55000,
        "bus": "ttl-half-duplex",
        "moq": 1,
        "capacity": 20,
        "gsxt_verified": True,
        "gsxt_evidence": "fixture-gsxt-c044",
        "unit_cents": 1400,
        "freight_cents": 400,
        "currency": "USD",
        "destination": "US-WA",
        **window,
    }
    return buyer, supplier


def gold_j3() -> tuple[dict[str, Any], dict[str, Any]]:
    window = _base_window()
    buyer = {
        "sku": "DM-J4340P-2EC",
        "torque_mnm": 9000,
        "voltage_mv": 24000,
        "mass_mg": 400000,
        "bus": "can",
        "quantity": 2,
        "gsxt_required": False,
        "ddp_target_cents": 80000,
        "currency": "USD",
        "destination": "US-WA",
        **window,
    }
    supplier = {
        "sku": "DM-J4340P-2EC",
        "torque_mnm": 9000,
        "voltage_mv": 24000,
        "mass_mg": 370000,
        "bus": "can",
        "moq": 1,
        "capacity": 8,
        "gsxt_verified": "unknown",
        "unit_cents": 21000,
        "freight_cents": 1500,
        "currency": "USD",
        "destination": "US-WA",
        **window,
    }
    return buyer, supplier


FIXTURES = {
    "gold": gold_c044,
    "gold_j3": gold_j3,
}


def _load_compare_inputs(payload: dict[str, Any]) -> tuple[Any, Any]:
    name = payload.get("fixture")
    if isinstance(name, str) and name in FIXTURES and "buyer_record" not in payload:
        return FIXTURES[name]()
    buyer = payload.get("buyer_record", payload.get("buyer"))
    supplier = payload.get("supplier_record", payload.get("supplier"))
    if isinstance(name, str) and name in FIXTURES and buyer is None and supplier is None:
        return FIXTURES[name]()
    return buyer, supplier


def _content_digest(card: dict[str, Any]) -> str:
    body = {
        "card_id": card["card_id"],
        "revision": card["revision"],
        "expires_at": card["expires_at"],
        "commitments": card["commitments"],
    }
    return _sha256_hex(_canonical(body).encode("ascii"))


def _commit_record(record: dict[str, Any], salt: bytes) -> dict[str, str]:
    commitments = {}
    for field in COMMIT_FIELDS:
        if field not in record:
            continue
        payload = _canonical({"f": field, "v": record[field]}).encode("utf-8")
        commitments[field] = _hmac_hex(salt, payload)
    return commitments


def make_card(record: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(record, dict):
        raise _Reject("malformed")
    salt = secrets.token_bytes(32)
    card_id = secrets.token_hex(16)
    revision = record.get("revision")
    expires = record.get("expires_at")
    if not isinstance(revision, int) or isinstance(revision, bool) or revision < 1:
        raise _Reject("malformed")
    if not isinstance(expires, int) or isinstance(expires, bool):
        raise _Reject("malformed")
    public = {
        "schema": SCHEMA,
        "card_id": card_id,
        "revision": revision,
        "expires_at": expires,
        "commitments": _commit_record(record, salt),
    }
    public["content_digest"] = _content_digest(public)
    _STATE["cards"][card_id] = {
        "salt": salt,
        "record": json.loads(_canonical(record)),
        "public": public,
    }
    _save_state()
    return json.loads(_canonical(public))


def open_local_pair(pair_id: str | None = None) -> str:
    pid = pair_id or secrets.token_hex(12)
    _STATE["pairs"][pid] = {
        "buyer_key": secrets.token_bytes(32),
        "supplier_key": secrets.token_bytes(32),
        "buyer_card": None,
        "supplier_card": None,
        "consents": {},
        "used_nonces": set(),
        "revealed": False,
    }
    _save_state()
    return pid


def bind_pair_cards(pair_id: str, buyer_card_id: str, supplier_card_id: str) -> None:
    pair = _STATE["pairs"].get(pair_id)
    if pair is None:
        raise _Reject("consent")
    if buyer_card_id not in _STATE["cards"] or supplier_card_id not in _STATE["cards"]:
        raise _Reject("malformed")
    pair["buyer_card"] = buyer_card_id
    pair["supplier_card"] = supplier_card_id
    pair["consents"] = {}
    pair["used_nonces"] = set()
    pair["revealed"] = False
    _save_state()


def pair_content_digest(pair_id: str) -> str:
    pair = _STATE["pairs"][pair_id]
    buyer = _STATE["cards"][pair["buyer_card"]]["public"]
    supplier = _STATE["cards"][pair["supplier_card"]]["public"]
    body = {
        "pair": pair_id,
        "buyer": buyer["content_digest"],
        "supplier": supplier["content_digest"],
        "buyer_revision": buyer["revision"],
        "supplier_revision": supplier["revision"],
    }
    return _sha256_hex(_canonical(body).encode("ascii"))


def make_consent_mac(
    pair_id: str,
    party: str,
    revision: int,
    content_digest: str,
    expiry: int,
    nonce: str,
) -> str:
    pair = _STATE["pairs"][pair_id]
    key = pair["buyer_key"] if party == "buyer" else pair["supplier_key"]
    msg = _canonical(
        {
            "pair": pair_id,
            "revision": revision,
            "content_digest": content_digest,
            "expiry": expiry,
            "nonce": nonce,
        }
    ).encode("ascii")
    return _hmac_hex(key, msg)


def _identify_consent(pair: dict[str, Any], payload: dict[str, Any]) -> str:
    mac = payload.get("mac")
    if not isinstance(mac, str) or len(mac) != 64:
        raise _Reject("consent")
    try:
        revision = _as_int(payload.get("revision"), allow_zero=False)
        expiry = _as_int(payload.get("expiry"))
    except _Reject:
        raise _Reject("consent")
    digest = payload.get("content_digest")
    nonce = payload.get("nonce")
    pair_id = payload.get("pair")
    if not isinstance(digest, str) or not isinstance(nonce, str) or not nonce:
        raise _Reject("consent")
    if not isinstance(pair_id, str):
        raise _Reject("consent")
    msg = _canonical(
        {
            "pair": pair_id,
            "revision": revision,
            "content_digest": digest,
            "expiry": expiry,
            "nonce": nonce,
        }
    ).encode("ascii")
    buyer_ok = hmac.compare_digest(_hmac_hex(pair["buyer_key"], msg), mac)
    supplier_ok = hmac.compare_digest(_hmac_hex(pair["supplier_key"], msg), mac)
    if buyer_ok and not supplier_ok:
        return "buyer"
    if supplier_ok and not buyer_ok:
        return "supplier"
    raise _Reject("consent")


def _pair_revision(pair: dict[str, Any]) -> int:
    buyer = _STATE["cards"][pair["buyer_card"]]["public"]
    supplier = _STATE["cards"][pair["supplier_card"]]["public"]
    return max(int(buyer["revision"]), int(supplier["revision"]))


def _sample() -> dict[str, Any]:
    return _receipt(
        "sample",
        {
            "ok": True,
            "example": {
                "need": "Match an exact motor SKU privately before any purchase.",
                "public_family_refs": [
                    {
                        "source": "https://github.com/TheRobotStudio/SO-ARM100/blob/main/README.md",
                        "lines": [
                            "STS3215 Servo 7.4V, 1/191 gear (C044)",
                            "STS3215 Servo 7.4V, 1/147 gear (C046)",
                        ],
                    },
                    {
                        "source": "https://github.com/TheRobotStudio/SO-ARM100/issues/161",
                        "note": "Buyers asked for C044 and C046 alternatives. Suffix and gear ratio stay part of the SKU.",
                    },
                    {
                        "source": "https://docs.openarm.dev/1.0/hardware/bill-of-materials/procuring-components/",
                        "lines": [
                            "J3 motor DM-J4340P-2EC",
                            "J4 motor DM-J4340-2EC",
                        ],
                    },
                ],
                "compare_fields": [
                    "sku",
                    "torque_mnm at voltage_mv",
                    "mass_mg",
                    "bus",
                    "moq",
                    "capacity",
                    "quantity",
                    "gsxt_required and evidence",
                    "ddp_target_cents",
                    "currency",
                    "destination",
                    "unit_cents",
                    "freight_cents",
                ],
                "outcomes": list(OUTCOMES),
                "public_result_has_no_values": True,
                "fictional_gold_sku": "STS3215-C044",
                "suffix_counterexample": "STS3215-C046",
            },
        },
    )


def _op_compare(payload: dict[str, Any]) -> dict[str, Any]:
    now = _now()
    previous = _STATE["clock"]
    result = {"outcome": "mismatch", "reasons": ["malformed"]}
    try:
        if payload.get("fixture") in FIXTURES:
            set_clock(_fixture_clock())
        now = _now()
        buyer, supplier = _load_compare_inputs(payload)
        result = _compare_records(buyer, supplier, now)
    finally:
        _STATE["clock"] = previous
    ok = result["outcome"] == "match"
    return _receipt(
        "compare",
        {"ok": ok, "outcome": result["outcome"], "reasons": result["reasons"]},
    )


def _op_card(payload: dict[str, Any]) -> dict[str, Any]:
    record = payload.get("record")
    try:
        public = make_card(record)
    except _Reject as exc:
        return _public_fail("card", exc.group, exc.outcome)
    return _receipt("card", {"ok": True, "card": public})


def _op_consent(payload: dict[str, Any]) -> dict[str, Any]:
    pair_id = payload.get("pair")
    pair = _STATE["pairs"].get(pair_id) if isinstance(pair_id, str) else None
    if pair is None or pair["buyer_card"] is None:
        return _public_fail("consent", "consent")
    try:
        party = _identify_consent(pair, payload)
        now = _now()
        expiry = _as_int(payload.get("expiry"))
        if now > expiry:
            raise _Reject("freshness", "need_evidence")
        expected = pair_content_digest(pair_id)
        if payload.get("content_digest") != expected:
            raise _Reject("consent")
        if int(payload.get("revision")) != _pair_revision(pair):
            raise _Reject("consent")
        nonce = payload.get("nonce")
        if nonce in pair["used_nonces"]:
            raise _Reject("consent")
        pair["consents"][party] = {
            "revision": int(payload["revision"]),
            "content_digest": payload["content_digest"],
            "expiry": expiry,
            "nonce": nonce,
        }
        _save_state()
    except _Reject as exc:
        return _public_fail("consent", exc.group, "mismatch" if exc.group != "freshness" else "need_evidence")
    return _receipt("consent", {"ok": True, "accepted": True})


def _op_reveal(payload: dict[str, Any]) -> dict[str, Any]:
    pair_id = payload.get("pair")
    pair = _STATE["pairs"].get(pair_id) if isinstance(pair_id, str) else None
    if pair is None or pair["buyer_card"] is None:
        return _public_fail("reveal", "consent")
    nonce = payload.get("nonce")
    now = _now()
    buyer_c = pair["consents"].get("buyer")
    supplier_c = pair["consents"].get("supplier")
    if buyer_c is None or supplier_c is None:
        return _public_fail("reveal", "consent")
    if buyer_c["nonce"] != supplier_c["nonce"] or nonce != buyer_c["nonce"]:
        return _public_fail("reveal", "consent")
    if nonce in pair["used_nonces"] or pair["revealed"]:
        return _public_fail("reveal", "consent")
    if now > buyer_c["expiry"] or now > supplier_c["expiry"]:
        return _public_fail("reveal", "freshness", "need_evidence")
    expected = pair_content_digest(pair_id)
    if buyer_c["content_digest"] != expected or supplier_c["content_digest"] != expected:
        return _public_fail("reveal", "consent")
    if buyer_c["revision"] != _pair_revision(pair) or supplier_c["revision"] != _pair_revision(pair):
        return _public_fail("reveal", "consent")
    buyer_card = _STATE["cards"][pair["buyer_card"]]
    supplier_card = _STATE["cards"][pair["supplier_card"]]
    if _commit_record(buyer_card["record"], buyer_card["salt"]) != buyer_card["public"]["commitments"]:
        return _public_fail("reveal", "consent")
    if _commit_record(supplier_card["record"], supplier_card["salt"]) != supplier_card["public"]["commitments"]:
        return _public_fail("reveal", "consent")
    pair["used_nonces"].add(nonce)
    pair["revealed"] = True
    _save_state()
    return _receipt(
        "reveal",
        {
            "ok": True,
            "buyer": buyer_card["record"],
            "supplier": supplier_card["record"],
        },
    )


def _eligible_offer(line: dict[str, Any], offer: dict[str, Any]) -> str | None:
    try:
        sku_l = _as_sku(line.get("sku"))
        qty = _as_int(line.get("quantity"), allow_zero=False)
        sku_o = _as_sku(offer.get("sku"))
        moq = _as_int(offer.get("moq"), allow_zero=False)
        cap = _as_int(offer.get("capacity"), allow_zero=False)
        _as_int(offer.get("unit_cents"))
        _as_int(offer.get("freight_cents"))
        supplier = offer.get("supplier")
        if not isinstance(supplier, str) or not supplier.strip() or _is_unknown(supplier):
            return "identity"
    except _Reject as exc:
        return exc.group
    if sku_l != sku_o:
        return "identity"
    if qty < moq or qty > cap:
        return "quantity"
    return None


def _op_bridge(payload: dict[str, Any]) -> dict[str, Any]:
    lines = payload.get("lines")
    offers = payload.get("offers")
    if not isinstance(lines, list) or not isinstance(offers, list):
        return _public_fail("bridge", "malformed")
    eligible = []
    rejected = []
    for i, line in enumerate(lines):
        if not isinstance(line, dict):
            rejected.append({"line": i, "reason": "malformed"})
            continue
        for j, offer in enumerate(offers):
            if not isinstance(offer, dict):
                rejected.append({"line": i, "offer": j, "reason": "malformed"})
                continue
            reason = _eligible_offer(line, offer)
            if reason is None:
                eligible.append({"line": i, "offer": j})
            else:
                rejected.append({"line": i, "offer": j, "reason": reason})
    return _receipt("bridge", {"ok": True, "eligible": eligible, "rejected": rejected})


def handle(operation: str, payload: dict) -> dict:
    if not isinstance(operation, str) or not isinstance(payload, dict):
        return _public_fail("invalid", "malformed")
    op = operation.strip()
    if op == "sample":
        return _sample()
    if op == "compare":
        return _op_compare(payload)
    if op == "card":
        return _op_card(payload)
    if op == "consent":
        return _op_consent(payload)
    if op == "reveal":
        return _op_reveal(payload)
    if op == "bridge":
        return _op_bridge(payload)
    return _public_fail(op or "invalid", "malformed")


def _selftest() -> dict[str, Any]:
    reset_local_state()
    set_clock(_fixture_clock())
    failures: list[str] = []

    def check(name: str, cond: bool) -> None:
        if not cond:
            failures.append(name)

    gold = handle("compare", {"fixture": "gold"})
    check("gold", gold.get("outcome") == "match" and gold.get("reasons") == [])

    buyer, supplier = gold_c044()
    swapped = dict(supplier)
    swapped["sku"] = "STS3215-C046"
    suffix = handle("compare", {"buyer_record": buyer, "supplier_record": swapped})
    check("suffix", suffix.get("outcome") == "mismatch" and "identity" in suffix.get("reasons", []))

    j3b, j3s = gold_j3()
    j3 = handle("compare", {"buyer_record": j3b, "supplier_record": j3s})
    check("gold_j3", j3.get("outcome") == "match")
    j4 = dict(j3s)
    j4["sku"] = "DM-J4340-2EC"
    jsub = handle("compare", {"buyer_record": j3b, "supplier_record": j4})
    check("j_suffix", jsub.get("outcome") == "mismatch" and "identity" in jsub.get("reasons", []))

    high = dict(supplier)
    high["unit_cents"] = 9000
    high_r = handle("compare", {"buyer_record": buyer, "supplier_record": high})
    check("high_price", high_r.get("outcome") == "mismatch" and "commercial" in high_r.get("reasons", []))

    unknown = dict(supplier)
    unknown["gsxt_verified"] = "unknown"
    unknown.pop("gsxt_evidence", None)
    unk = handle("compare", {"buyer_record": buyer, "supplier_record": unknown})
    check("unknown_docs", unk.get("outcome") == "need_evidence" and "evidence" in unk.get("reasons", []))

    recovered = dict(unknown)
    recovered["gsxt_verified"] = True
    recovered["gsxt_evidence"] = "fixture-gsxt-c044"
    rec = handle("compare", {"buyer_record": buyer, "supplier_record": recovered})
    check("recovery_docs", rec.get("outcome") == "match")

    bad = dict(supplier)
    bad["unit_cents"] = float("nan")
    mal = handle("compare", {"buyer_record": buyer, "supplier_record": bad})
    check("nan", mal.get("outcome") == "mismatch" and "malformed" in mal.get("reasons", []))

    inf = dict(supplier)
    inf["freight_cents"] = float("inf")
    inf_r = handle("compare", {"buyer_record": buyer, "supplier_record": inf})
    check("inf", inf_r.get("outcome") != "match")

    stale_b = dict(buyer)
    stale_b["expires_at"] = _fixture_clock() - 1
    stale = handle("compare", {"buyer_record": stale_b, "supplier_record": supplier})
    check("stale_input", stale.get("outcome") != "match")

    sample = handle("sample", {})
    dumped = json.dumps(sample)
    check("sample_public", "1400" not in dumped and sample.get("ok") is True)

    card_a = handle("card", {"record": buyer})["card"]
    card_b = handle("card", {"record": buyer})["card"]
    check(
        "unlinkable",
        card_a["commitments"] != card_b["commitments"] and card_a["card_id"] != card_b["card_id"],
    )
    check("salted", "sku" in card_a["commitments"] and buyer["sku"] not in json.dumps(card_a))

    pair = open_local_pair("pair-self")
    bind_pair_cards(pair, card_a["card_id"], handle("card", {"record": supplier})["card"]["card_id"])
    digest = pair_content_digest(pair)
    rev = 1
    expiry = _fixture_clock() + 600
    nonce = "n1"
    buyer_mac = make_consent_mac(pair, "buyer", rev, digest, expiry, nonce)
    uni = handle(
        "consent",
        {
            "pair": pair,
            "revision": rev,
            "content_digest": digest,
            "expiry": expiry,
            "nonce": nonce,
            "mac": buyer_mac,
            "party": "supplier",
            "authenticated": True,
        },
    )
    check("consent_buyer", uni.get("ok") is True)
    denied = handle("reveal", {"pair": pair, "nonce": nonce, "party": "buyer"})
    check("unilateral", denied.get("ok") is False)

    supplier_mac = make_consent_mac(pair, "supplier", rev, digest, expiry, nonce)
    handle(
        "consent",
        {
            "pair": pair,
            "revision": rev,
            "content_digest": digest,
            "expiry": expiry,
            "nonce": nonce,
            "mac": supplier_mac,
        },
    )
    revealed = handle("reveal", {"pair": pair, "nonce": nonce})
    check("reveal_ok", revealed.get("ok") is True and revealed["buyer"]["sku"] == "STS3215-C044")
    again = handle("reveal", {"pair": pair, "nonce": nonce})
    check("repeat_reveal", again.get("ok") is False)

    pair2 = open_local_pair("pair-stale")
    bcard = make_card(buyer)
    scard = make_card(supplier)
    bind_pair_cards(pair2, bcard["card_id"], scard["card_id"])
    digest2 = pair_content_digest(pair2)
    old_exp = _fixture_clock() - 5
    nonce2 = "n2"
    handle(
        "consent",
        {
            "pair": pair2,
            "revision": 1,
            "content_digest": digest2,
            "expiry": old_exp,
            "nonce": nonce2,
            "mac": make_consent_mac(pair2, "buyer", 1, digest2, old_exp, nonce2),
        },
    )
    stale_c = handle(
        "consent",
        {
            "pair": pair2,
            "revision": 1,
            "content_digest": digest2,
            "expiry": old_exp,
            "nonce": nonce2,
            "mac": make_consent_mac(pair2, "supplier", 1, digest2, old_exp, nonce2),
        },
    )
    check("stale_approval", stale_c.get("ok") is False)

    pair3 = open_local_pair("pair-change")
    b3 = make_card(buyer)
    s3 = make_card(supplier)
    bind_pair_cards(pair3, b3["card_id"], s3["card_id"])
    d3 = pair_content_digest(pair3)
    n3 = "n3"
    exp3 = _fixture_clock() + 600
    handle(
        "consent",
        {
            "pair": pair3,
            "revision": 1,
            "content_digest": d3,
            "expiry": exp3,
            "nonce": n3,
            "mac": make_consent_mac(pair3, "buyer", 1, d3, exp3, n3),
        },
    )
    handle(
        "consent",
        {
            "pair": pair3,
            "revision": 1,
            "content_digest": d3,
            "expiry": exp3,
            "nonce": n3,
            "mac": make_consent_mac(pair3, "supplier", 1, d3, exp3, n3),
        },
    )
    changed = dict(supplier)
    changed["unit_cents"] = 1500
    changed["revision"] = 2
    new_s = make_card(changed)
    bind_pair_cards(pair3, b3["card_id"], new_s["card_id"])
    changed_reveal = handle("reveal", {"pair": pair3, "nonce": n3})
    check("changed_terms", changed_reveal.get("ok") is False)

    bridge = handle(
        "bridge",
        {
            "lines": [{"sku": "STS3215-C044", "quantity": 2}, {"sku": "DM-J4340P-2EC", "quantity": 2}],
            "offers": [
                {
                    "supplier": "fixture-a",
                    "sku": "STS3215-C046",
                    "capacity": 10,
                    "moq": 1,
                    "unit_cents": 1100,
                    "freight_cents": 200,
                },
                {
                    "supplier": "fixture-b",
                    "sku": "STS3215-C044",
                    "capacity": 10,
                    "moq": 1,
                    "unit_cents": 1400,
                    "freight_cents": 200,
                },
                {
                    "supplier": "fixture-c",
                    "sku": "DM-J4340P-2EC",
                    "capacity": 4,
                    "moq": 1,
                    "unit_cents": 21000,
                    "freight_cents": 900,
                },
            ],
        },
    )
    dumped_b = json.dumps(bridge)
    check("bridge", bridge.get("eligible") == [{"line": 0, "offer": 1}, {"line": 1, "offer": 2}])
    check("bridge_private", "fixture-a" not in dumped_b and "1400" not in dumped_b and "STS3215" not in dumped_b)

    compare_dump = json.dumps(gold)
    check("compare_private", "STS3215" not in compare_dump and "1400" not in compare_dump)

    reset_local_state()
    return {
        "ok": not failures,
        "failures": failures,
        "checked": 22 - len(failures) if failures else 22,
        "failed": len(failures),
    }


def _read_json(path: str) -> Any:
    from pathlib import Path

    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write_json(path: str, value: Any, *, private: bool = False) -> None:
    import os
    from pathlib import Path

    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if private:
        try:
            os.chmod(dest, 0o600)
        except OSError:
            pass


def _parse_cli(argv: list[str]) -> tuple[dict[str, str], list[str]]:
    flags: dict[str, str] = {}
    rest: list[str] = []
    i = 1
    while i < len(argv):
        item = argv[i]
        if item in {"--state", "--clock", "--buyer", "--supplier", "--record", "--out", "--pair", "--party", "--nonce", "--mac", "--digest", "--expiry", "--revision", "--buyer-card", "--supplier-card"}:
            if i + 1 >= len(argv):
                raise ValueError("missing value for " + item)
            flags[item[2:].replace("-", "_")] = argv[i + 1]
            i += 2
            continue
        rest.append(item)
        i += 1
    return flags, rest


def _cli(argv: list[str]) -> int:
    if len(argv) < 2 or argv[1] in {"-h", "--help"}:
        sys.stdout.write(
            "intent_clear.py [--state DIR] [--clock UNIX] "
            "sample|compare|selftest|bench|card|card-demo|pair-open|pair-bind|pair-digest|consent-mac|consent|reveal\n"
        )
        return 0
    try:
        flags, rest = _parse_cli(argv)
    except ValueError:
        sys.stderr.write("The request was refused.\n")
        return 2
    try:
        return _cli_dispatch(flags, rest)
    except Exception:
        sys.stderr.write("The request was refused.\n")
        return 2


def _cli_dispatch(flags: dict[str, str], rest: list[str]) -> int:
    if flags.get("state"):
        set_state_dir(flags["state"])
    if flags.get("clock"):
        set_clock(int(flags["clock"]))
    if not rest:
        sys.stderr.write("unknown command\n")
        return 2
    cmd = rest[0]
    if cmd == "sample":
        json.dump(handle("sample", {}), sys.stdout, indent=2, sort_keys=True)
        sys.stdout.write("\n")
        return 0
    if cmd == "compare":
        payload: dict[str, Any] = {"fixture": "gold"}
        if flags.get("buyer") or flags.get("supplier"):
            if not flags.get("buyer") or not flags.get("supplier"):
                sys.stderr.write("compare needs both --buyer FILE and --supplier FILE\n")
                return 2
            payload = {
                "buyer_record": _read_json(flags["buyer"]),
                "supplier_record": _read_json(flags["supplier"]),
            }
        elif len(rest) > 1:
            payload = json.loads(rest[1])
        json.dump(handle("compare", payload), sys.stdout, indent=2, sort_keys=True)
        sys.stdout.write("\n")
        return 0
    if cmd == "selftest":
        result = _selftest()
        json.dump(result, sys.stdout, indent=2, sort_keys=True)
        sys.stdout.write("\n")
        return 0 if result["ok"] else 1
    if cmd == "bench":
        set_clock(_fixture_clock())
        buyer, supplier = gold_c044()
        n = 400
        t0 = time.perf_counter()
        for _ in range(n):
            handle("compare", {"buyer_record": buyer, "supplier_record": supplier})
        elapsed = time.perf_counter() - t0
        json.dump(
            {
                "operation": "compare",
                "n": n,
                "seconds": round(elapsed, 6),
                "per_compare_ms": round((elapsed / n) * 1000, 4),
            },
            sys.stdout,
            indent=2,
            sort_keys=True,
        )
        sys.stdout.write("\n")
        return 0
    if cmd == "card":
        if not flags.get("record"):
            sys.stderr.write("card needs --record FILE\n")
            return 2
        result = handle("card", {"record": _read_json(flags["record"])})
        if flags.get("out") and result.get("ok"):
            _write_json(flags["out"], result["card"], private=False)
        json.dump(result, sys.stdout, indent=2, sort_keys=True)
        sys.stdout.write("\n")
        return 0 if result.get("ok") else 1
    if cmd == "card-demo":
        set_clock(_fixture_clock())
        buyer, _supplier = gold_c044()
        result = handle("card", {"record": buyer})
        public = {"ok": result.get("ok"), "card": result.get("card"), "private_values_omitted": True}
        json.dump(public, sys.stdout, indent=2, sort_keys=True)
        sys.stdout.write("\n")
        return 0 if result.get("ok") else 1
    if cmd == "pair-open":
        pair_id = flags.get("pair") or open_local_pair()
        if flags.get("pair"):
            open_local_pair(pair_id)
        json.dump({"ok": True, "pair": pair_id, "public": True}, sys.stdout, indent=2, sort_keys=True)
        sys.stdout.write("\n")
        return 0
    if cmd == "pair-bind":
        try:
            bind_pair_cards(flags["pair"], flags["buyer_card"], flags["supplier_card"])
        except (KeyError, _Reject):
            json.dump(_public_fail("pair-bind", "malformed"), sys.stdout, indent=2, sort_keys=True)
            sys.stdout.write("\n")
            return 1
        json.dump({"ok": True, "pair": flags["pair"]}, sys.stdout, indent=2, sort_keys=True)
        sys.stdout.write("\n")
        return 0
    if cmd == "pair-digest":
        digest = pair_content_digest(flags["pair"])
        json.dump({"ok": True, "pair": flags["pair"], "content_digest": digest}, sys.stdout, indent=2, sort_keys=True)
        sys.stdout.write("\n")
        return 0
    if cmd == "consent-mac":
        mac = make_consent_mac(
            flags["pair"],
            flags["party"],
            int(flags["revision"]),
            flags["digest"],
            int(flags["expiry"]),
            flags["nonce"],
        )
        json.dump({"ok": True, "mac": mac, "private_key_omitted": True}, sys.stdout, indent=2, sort_keys=True)
        sys.stdout.write("\n")
        return 0
    if cmd == "consent":
        payload = {
            "pair": flags.get("pair"),
            "revision": int(flags["revision"]) if flags.get("revision") else None,
            "content_digest": flags.get("digest"),
            "expiry": int(flags["expiry"]) if flags.get("expiry") else None,
            "nonce": flags.get("nonce"),
            "mac": flags.get("mac"),
        }
        result = handle("consent", payload)
        json.dump(result, sys.stdout, indent=2, sort_keys=True)
        sys.stdout.write("\n")
        return 0 if result.get("ok") else 1
    if cmd == "reveal":
        result = handle("reveal", {"pair": flags.get("pair"), "nonce": flags.get("nonce")})
        json.dump(result, sys.stdout, indent=2, sort_keys=True)
        sys.stdout.write("\n")
        return 0 if result.get("ok") else 1
    sys.stderr.write("unknown command\n")
    return 2


if __name__ == "__main__":
    raise SystemExit(_cli(sys.argv))
