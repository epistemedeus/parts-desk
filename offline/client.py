#!/usr/bin/env python3
"""Offline kit: compile a parts list, compare fictional offers, allocate freight.

Calls the packet compiler, private matcher, evidence verifier, and CP-SAT
allocator. Does not place orders, move money, or fetch the network.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

import hardware_compiler as hc
import intent_clear as ic
import metrology_seal as ms
import shipping

SCHEMA = "parts-offer-kit.v1"
PUBLIC_KEYS = (
    "ok",
    "schema",
    "status",
    "feasible",
    "optimal",
    "supplier_count",
    "line_count",
    "within_budget",
    "held_line_count",
    "rejected_offer_count",
    "evidence_ok",
    "invoice_ok",
    "question",
    "limits",
)
REVISION_COEXIST = frozenset({"DM-J4340P-2EC", "DM-J4340-2EC"})
WINDOW = {"revision": 1, "observed_at": 1766999940, "expires_at": 1767003600}


def canonical_sku(raw: Any) -> str:
    sku, _, _ = hc._normalize_sku(str(raw or ""))
    return sku


def _refuse(status: str, question: str, **extra: Any) -> dict[str, Any]:
    out = {
        "ok": False,
        "schema": SCHEMA,
        "status": status,
        "feasible": False,
        "optimal": False,
        "supplier_count": 0,
        "line_count": 0,
        "within_budget": False,
        "held_line_count": extra.pop("held_line_count", 0),
        "rejected_offer_count": extra.pop("rejected_offer_count", 0),
        "evidence_ok": extra.pop("evidence_ok", None),
        "invoice_ok": extra.pop("invoice_ok", None),
        "question": question,
        "limits": _limits(),
        "private": extra.pop("private", {}),
    }
    out.update(extra)
    return out


def _limits() -> list[str]:
    return [
        "Local plan only. No order is released.",
        "Catalog labels are not a physical lot test.",
        "A local signature is not factory or registry verification.",
        "Fictional offers in the sample are not quotes.",
        "An organization-code note, vendor assertion, or signature is not a GSXT check.",
    ]


def _public_question(status: str, fallback: str) -> str:
    mapping = {
        "held": "Name the missing revision or other held field before comparing offers.",
        "no_compatible_offer": "No offer matched the exact identity, revision, currency, destination, units, and delivery terms.",
        "infeasible": "No allocation meets quantity, capacity, minimum order, and the named budget.",
        "timeout": "The time budget ended before a feasible plan was proved.",
        "invalid": "The allocation inputs were refused.",
        "invoice_rejected": "The invoice does not match the local plan, freight, or approved budget.",
        "evidence_rejected": "The evidence report did not verify against the pinned keys.",
        "overspend": "The plan would exceed the named approved budget.",
        "consent_required": "Private disclosure needs authenticated approval from both sides.",
        "optimal": "Review the local plan. No order is released until book-keeping and supplier consent.",
        "feasible": "Review the local plan. No order is released until book-keeping and supplier consent.",
    }
    if status in mapping:
        return mapping[status]
    text = fallback or "Supply a complete local packet."
    banned = (
        "DM-J",
        "ST-3215",
        "STS3215",
        "C044",
        "C046",
        "TEST-DEST",
        "V1.0",
        "V1.1",
        "fictional-",
    )
    if any(token in text for token in banned):
        return "The parts list or offers were refused. Check identity, revision, units, destination, and budget."
    return text


def public_view(result: dict[str, Any]) -> dict[str, Any]:
    view = {key: result.get(key) for key in PUBLIC_KEYS}
    view["limits"] = list(result.get("limits") or _limits())
    status = str(result.get("status") or "")
    view["question"] = _public_question(status, str(result.get("question") or ""))
    return view


def _need_text(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    text = value.strip()
    return text or None


def _need_int(value: Any, *, allow_zero: bool = False) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if value < 0 or (value == 0 and not allow_zero):
        return None
    return value


def _catalog_revision(raw: Any) -> str | None:
    if raw in (None, "", "unmarked", "unknown"):
        return None
    return str(raw).strip()


def _ratio_token(raw: Any) -> str | None:
    if raw in (None, ""):
        return None
    text = str(raw).strip()
    return text or None


def _ratio_key(raw: Any) -> str | None:
    token = _ratio_token(raw)
    if token is None:
        return None
    return token.replace(":", "/").replace(" ", "") or None


def _compiled_ratio(compiled_line: dict[str, Any]) -> str | None:
    ratio = compiled_line.get("ratio") or {}
    if isinstance(ratio, dict):
        return _ratio_token(ratio.get("project_claim") or ratio.get("value"))
    return _ratio_token(ratio)


def _line_identity(
    sku: Any,
    joint: Any,
    revision: Any,
    voltage_v: Any = None,
    ratio: Any = None,
    torque_mnm: Any = None,
    mass_mg: Any = None,
) -> tuple[Any, ...]:
    voltage = None if voltage_v is None else float(voltage_v)
    torque = None if torque_mnm is None else int(torque_mnm)
    mass = None if mass_mg is None else int(mass_mg)
    return (
        canonical_sku(sku),
        str(joint or ""),
        _catalog_revision(revision) or "",
        voltage,
        _ratio_key(ratio) or "",
        torque,
        mass,
    )


def _compiled_identity(compiled_line: dict[str, Any]) -> tuple[Any, ...]:
    voltage = (compiled_line.get("voltage") or {}).get("value_v")
    return _line_identity(
        compiled_line.get("sku"),
        compiled_line.get("joint"),
        compiled_line.get("revision"),
        voltage,
        _compiled_ratio(compiled_line),
        _line_torque_mnm(compiled_line),
        _line_mass_mg(compiled_line),
    )


def _eligible_compiled_lines(compiled: dict[str, Any]) -> list[dict[str, Any]]:
    eligible_rows = compiled.get("solver_handoff", {}).get("eligible_lines") or []
    matched: list[dict[str, Any]] = []
    used: set[int] = set()
    for row in eligible_rows:
        for idx, line in enumerate(compiled.get("lines") or []):
            if idx in used:
                continue
            if line.get("sku") != row.get("sku"):
                continue
            if (line.get("joint") or None) != (row.get("joint") or None):
                continue
            if _catalog_revision(line.get("revision")) != _catalog_revision(row.get("revision")):
                continue
            if int(line.get("qty") or 0) != int(row.get("qty") or 0):
                continue
            matched.append(line)
            used.add(idx)
            break
    return matched


def _identity_groups(lines: list[dict[str, Any]]) -> dict[str, set[tuple[Any, ...]]]:
    groups: dict[str, set[tuple[Any, ...]]] = {}
    for line in lines:
        sku = canonical_sku(line.get("sku"))
        groups.setdefault(sku, set()).add(_compiled_identity(line))
    return groups


def _distinct_sku_specs(lines: list[dict[str, Any]]) -> bool:
    return any(len(idents) > 1 for idents in _identity_groups(lines).values())


def _packet_line_identity(line: dict[str, Any]) -> tuple[Any, ...]:
    voltage = line.get("voltage_v")
    return (
        canonical_sku(line.get("sku")),
        str(line.get("joint") or line.get("role") or ""),
        _catalog_revision(line.get("revision")) or "",
        None if voltage is None else float(voltage),
        _ratio_key(line.get("ratio")) or "",
    )


def _packet_distinct_sku_specs(packet: dict[str, Any]) -> bool:
    groups: dict[str, set[tuple[Any, ...]]] = {}
    for line in packet.get("lines") or []:
        if not isinstance(line, dict):
            continue
        sku = canonical_sku(line.get("sku"))
        groups.setdefault(sku, set()).add(_packet_line_identity(line))
    return any(len(idents) > 1 for idents in groups.values())


def _compiled_catalog_ratio(compiled_line: dict[str, Any]) -> str | None:
    ratio = compiled_line.get("ratio") or {}
    if isinstance(ratio, dict):
        return _ratio_token(ratio.get("value"))
    return _ratio_token(ratio)


def _buyer_ratio_mismatch(packet: dict[str, Any], compiled: dict[str, Any]) -> bool:
    compiled_lines = [line for line in compiled.get("lines") or [] if isinstance(line, dict)]
    for raw in packet.get("lines") or []:
        if not isinstance(raw, dict):
            continue
        buyer_ratio = _ratio_key(raw.get("ratio"))
        if not buyer_ratio:
            continue
        sku = canonical_sku(raw.get("sku"))
        joint = raw.get("joint") or raw.get("role")
        revision = _catalog_revision(raw.get("revision"))
        matched = None
        for line in compiled_lines:
            if line.get("sku") != sku:
                continue
            if joint and line.get("joint") and joint != line.get("joint"):
                continue
            line_rev = _catalog_revision(line.get("revision"))
            if revision and line_rev and revision != line_rev:
                continue
            matched = line
            break
        if matched is None:
            continue
        catalog_ratio = _ratio_key(_compiled_catalog_ratio(matched))
        if catalog_ratio and buyer_ratio != catalog_ratio:
            return True
    return False


def _economics(row: dict[str, Any]) -> tuple[Any, ...]:
    return (row.get("capacity"), row.get("moq"), row.get("unit_cents"), row.get("freight_cents"))


def _offer_conflicts(accepted: list[dict[str, Any]]) -> bool:
    seen: dict[tuple[Any, ...], tuple[Any, ...]] = {}
    for row in accepted:
        key = (row.get("supplier"), row.get("identity"))
        econ = _economics(row)
        prior = seen.get(key)
        if prior is None:
            seen[key] = econ
            continue
        if prior != econ:
            return True
    return False


def _matching_buyer_line(
    compiled_lines: list[dict[str, Any]],
    sku: str,
    joint: Any,
    offer_rev: str | None,
    offer_line: dict[str, Any],
) -> dict[str, Any] | None:
    candidates = []
    for line in compiled_lines:
        if line.get("sku") != sku:
            continue
        if joint and line.get("joint") and joint != line.get("joint"):
            continue
        buyer_rev = _catalog_revision(line.get("revision"))
        if sku in REVISION_COEXIST:
            if buyer_rev is None or offer_rev is None or buyer_rev != offer_rev:
                continue
        elif buyer_rev and offer_rev and buyer_rev != offer_rev:
            continue
        buyer_voltage = (line.get("voltage") or {}).get("value_v")
        offer_voltage = offer_line.get("voltage_v")
        if buyer_voltage is not None and offer_voltage is not None and float(buyer_voltage) != float(offer_voltage):
            continue
        buyer_ratio = _ratio_key(_compiled_catalog_ratio(line) or _compiled_ratio(line))
        offer_ratio = _ratio_key(offer_line.get("ratio"))
        if buyer_ratio and offer_ratio and buyer_ratio != offer_ratio:
            continue
        candidates.append(line)
    if not candidates:
        return None
    identities = {_compiled_identity(line) for line in candidates}
    if len(identities) > 1:
        return None
    return candidates[0]


def _validate_packet(packet: dict[str, Any]) -> str | None:
    buyer = packet.get("buyer")
    if not isinstance(buyer, dict):
        return "Name the buyer currency, destination, units, delivery terms, and approved budget."
    if not _need_text(buyer.get("currency")) or len(str(buyer.get("currency"))) != 3:
        return "Name a three-letter currency."
    if not _need_text(buyer.get("destination")):
        return "Name the destination."
    if not _need_text(buyer.get("delivery_terms")):
        return "Name valid delivery terms."
    if not _need_text(buyer.get("budget_name")):
        return "Name the approved budget."
    if _need_int(buyer.get("budget_cents"), allow_zero=True) is None:
        return "Give the approved budget as integer cents."
    units = buyer.get("units") or packet.get("units")
    if not isinstance(units, dict):
        return "Name units for voltage, mass, torque, and ratio."
    if units.get("voltage") not in {"V", "v"}:
        return "Use volts for voltage."
    if units.get("mass") not in {"g", "kg"}:
        return "Use grams or kilograms for mass."
    if units.get("torque") not in {"N.m", "N·m", "Nm"}:
        return "Use N.m for torque."
    if not isinstance(packet.get("lines"), list) or not packet["lines"]:
        return "Supply at least one parts-list line with SKU and quantity."
    if not isinstance(packet.get("offers"), list) or len(packet["offers"]) < 1:
        return "Supply fictional or local offers to compare."
    if "gsxt_required" in buyer and not isinstance(buyer.get("gsxt_required"), bool):
        return "Name whether a GSXT check is required as true or false."
    if "gsxt_confirmations" in buyer and not isinstance(buyer.get("gsxt_confirmations"), list):
        return "Supply buyer GSXT confirmations as a list."
    return None


def _compile_lines(packet: dict[str, Any]) -> dict[str, Any]:
    buyer = packet["buyer"]
    payload = {
        "buyer": buyer.get("name") or "buyer",
        "units": buyer.get("units") or packet.get("units"),
        "lines": packet["lines"],
        "evidence": packet.get("evidence") or [],
    }
    return hc.handle("compile", payload)


def _line_torque_mnm(compiled_line: dict[str, Any]) -> int | None:
    applied = (compiled_line.get("torque") or {}).get("applied_to_bom")
    if isinstance(applied, dict) and applied.get("rated_n_m") is not None:
        return int(round(float(applied["rated_n_m"]) * 1000))
    torque = compiled_line.get("torque") or {}
    if torque.get("status") == "sheet_agree":
        readings = torque.get("readings") or []
        if readings:
            rated = (readings[0].get("rated_n_m") or {}).get("7.4V")
            if rated is not None:
                return int(round(float(rated) * 1000))
    return None


def _line_mass_mg(compiled_line: dict[str, Any]) -> int | None:
    mass = compiled_line.get("mass") or {}
    grams = (mass.get("original") or {}).get("value")
    if grams is None:
        return None
    return int(round(float(grams) * 1000))


def _buyer_record(packet: dict[str, Any], compiled_line: dict[str, Any]) -> dict[str, Any] | None:
    buyer = packet["buyer"]
    sku = compiled_line["sku"]
    torque = _line_torque_mnm(compiled_line)
    mass = _line_mass_mg(compiled_line)
    voltage = (compiled_line.get("voltage") or {}).get("value_v")
    bus = _need_text(buyer.get("bus") or compiled_line.get("bus"))
    qty = compiled_line.get("qty")
    if None in (torque, mass, voltage, bus) or not isinstance(qty, int):
        return None
    rec = {
        "sku": sku,
        "torque_mnm": torque,
        "voltage_mv": int(round(float(voltage) * 1000)),
        "mass_mg": max(mass, 1),
        "bus": bus,
        "quantity": qty,
        "gsxt_required": buyer["gsxt_required"] if "gsxt_required" in buyer else False,
        "ddp_target_cents": int(buyer["budget_cents"]),
        "currency": buyer["currency"],
        "destination": buyer["destination"],
        "catalog_revision": _catalog_revision(compiled_line.get("revision")),
        **WINDOW,
    }
    if rec["catalog_revision"] is None:
        rec.pop("catalog_revision")
    return rec


def _offer_record(
    packet: dict[str, Any],
    offer: dict[str, Any],
    line: dict[str, Any],
    compiled_line: dict[str, Any],
) -> dict[str, Any] | None:
    sku = canonical_sku(line.get("sku"))
    voltage = line.get("voltage_v", (compiled_line.get("voltage") or {}).get("value_v"))
    bus = _need_text(line.get("bus") or offer.get("bus") or packet["buyer"].get("bus"))
    mass_mg = line.get("mass_mg")
    if mass_mg is None:
        mass_mg = _line_mass_mg(compiled_line)
    torque = line.get("torque_mnm")
    rev = _catalog_revision(line.get("revision") or line.get("catalog_revision"))
    if torque is None and rev and sku in REVISION_COEXIST:
        cat = hc.CATALOG.get(sku) or {}
        if rev.upper() in {"V1.1", "1.1"} and cat.get("v11_rated_n_m") is not None:
            torque = int(round(float(cat["v11_rated_n_m"]) * 1000))
        elif rev.upper() in {"V1.0", "1.0", "BASE"} and cat.get("rated_n_m") is not None:
            torque = int(round(float(cat["rated_n_m"]) * 1000))
    if torque is None:
        torque = _line_torque_mnm(compiled_line) if rev == _catalog_revision(compiled_line.get("revision")) else None
    if None in (voltage, bus, mass_mg, torque):
        return None
    rec = {
        "sku": sku,
        "torque_mnm": int(torque),
        "voltage_mv": int(round(float(voltage) * 1000)),
        "mass_mg": int(mass_mg),
        "bus": bus,
        "moq": line.get("moq", 1),
        "capacity": line.get("capacity"),
        "gsxt_verified": _raw_gsxt_verified(line, offer),
        "unit_cents": line.get("unit_cents"),
        "freight_cents": offer.get("freight_cents"),
        "currency": offer.get("currency"),
        "destination": offer.get("destination"),
        "catalog_revision": rev,
        **WINDOW,
    }
    evidence = _raw_gsxt_evidence(line, offer)
    if evidence is not None:
        rec["gsxt_evidence"] = evidence
    if rec["catalog_revision"] is None:
        rec.pop("catalog_revision")
    return rec


def _raw_gsxt_verified(line: dict[str, Any], offer: dict[str, Any]) -> Any:
    line_present = "gsxt_verified" in line
    offer_present = "gsxt_verified" in offer
    line_value = line.get("gsxt_verified") if line_present else None
    offer_value = offer.get("gsxt_verified") if offer_present else None
    if line_value is False or offer_value is False:
        return False
    if line_present:
        return line_value
    if offer_present:
        return offer_value
    return "unknown"


def _raw_gsxt_evidence(line: dict[str, Any], offer: dict[str, Any]) -> Any:
    if "gsxt_evidence" in line:
        return line.get("gsxt_evidence")
    if "gsxt_evidence" in offer:
        return offer.get("gsxt_evidence")
    return None


def _exact_token(value: Any) -> str | None:
    if not isinstance(value, str) or not value or value != value.strip():
        return None
    return value


def _company_id(record: dict[str, Any] | None) -> str | None:
    if not isinstance(record, dict) or "company_id" not in record:
        return None
    return _exact_token(record.get("company_id"))


def _ordinary_unknown_flag(value: Any) -> bool:
    return value == "unknown"


def _vendor_flag_blocked(record: dict[str, Any] | None) -> bool:
    if not isinstance(record, dict) or "gsxt_verified" not in record:
        return False
    value = record.get("gsxt_verified")
    if value is False:
        return True
    if value is True or _ordinary_unknown_flag(value):
        return False
    return True


def _vendor_gsxt_blocked(line: dict[str, Any], offer: dict[str, Any]) -> bool:
    return _vendor_flag_blocked(line) or _vendor_flag_blocked(offer)


def _offer_company_identity(offer: dict[str, Any]) -> str | None:
    offer_has = "company_id" in offer
    offer_id = _company_id(offer) if offer_has else None
    if offer_has and offer_id is None:
        return None
    line_ids: list[str] = []
    lines = offer.get("lines") or []
    saw_line = False
    missing_line_id = False
    for row in lines:
        if not isinstance(row, dict):
            return None
        saw_line = True
        if "company_id" not in row:
            missing_line_id = True
            continue
        line_id = _company_id(row)
        if line_id is None:
            return None
        line_ids.append(line_id)
    if offer_id is not None:
        if any(line_id != offer_id for line_id in line_ids):
            return None
        return offer_id
    if not saw_line or missing_line_id or not line_ids:
        return None
    if len(set(line_ids)) != 1:
        return None
    return line_ids[0]


def _supplier_company_identity(packet: dict[str, Any], supplier: str) -> str | None:
    identities: list[str | None] = []
    for offer in packet.get("offers") or []:
        if not isinstance(offer, dict):
            continue
        if _need_text(offer.get("supplier")) != supplier:
            continue
        identities.append(_offer_company_identity(offer))
    if not identities or any(item is None for item in identities):
        return None
    unique = set(identities)
    if len(unique) != 1:
        return None
    return identities[0]


def _buyer_gsxt_confirmation(
    packet: dict[str, Any],
    supplier: str,
    offer: dict[str, Any],
    line: dict[str, Any],
) -> dict[str, Any] | None:
    rows = packet["buyer"].get("gsxt_confirmations")
    if not isinstance(rows, list):
        return None
    matched = [row for row in rows if isinstance(row, dict) and row.get("supplier") == supplier]
    if len(matched) != 1:
        return None
    row = matched[0]
    if row.get("gsxt_verified") is not True:
        return None
    evidence = _exact_token(row.get("gsxt_evidence"))
    buyer_company = _company_id(row)
    offer_company = _offer_company_identity(offer)
    supplier_company = _supplier_company_identity(packet, supplier)
    if evidence is None or buyer_company is None or offer_company is None or supplier_company is None:
        return None
    if buyer_company != offer_company or buyer_company != supplier_company:
        return None
    if isinstance(line, dict) and "company_id" in line and _company_id(line) != buyer_company:
        return None
    return {"gsxt_verified": True, "gsxt_evidence": evidence, "company_id": buyer_company}


def _apply_buyer_gsxt(
    packet: dict[str, Any],
    supplier: str,
    offer: dict[str, Any],
    line: dict[str, Any],
    offer_rec: dict[str, Any],
) -> dict[str, Any]:
    required = packet["buyer"]["gsxt_required"] if "gsxt_required" in packet["buyer"] else False
    rec = dict(offer_rec)
    if required is not True:
        return rec
    blocked = _vendor_gsxt_blocked(line, offer) or _supplier_company_identity(packet, supplier) is None
    confirmation = None if blocked else _buyer_gsxt_confirmation(packet, supplier, offer, line)
    if confirmation is None:
        if _raw_gsxt_verified(line, offer) is False:
            rec["gsxt_verified"] = False
        else:
            rec["gsxt_verified"] = "unknown"
            rec.pop("gsxt_evidence", None)
        return rec
    rec["gsxt_verified"] = True
    rec["gsxt_evidence"] = confirmation["gsxt_evidence"]
    return rec


def _commercial_mismatch(packet: dict[str, Any], offer: dict[str, Any]) -> str | None:
    buyer = packet["buyer"]
    if offer.get("currency") != buyer.get("currency"):
        return "currency"
    if offer.get("destination") != buyer.get("destination"):
        return "destination"
    if offer.get("delivery_terms") != buyer.get("delivery_terms"):
        return "delivery_terms"
    buyer_units = buyer.get("units") or packet.get("units")
    if offer.get("units") != buyer_units:
        return "units"
    if _need_int(offer.get("freight_cents"), allow_zero=True) is None:
        return "freight"
    return None


def _match_offers(packet: dict[str, Any], compiled: dict[str, Any]) -> dict[str, Any]:
    held = compiled.get("solver_handoff", {}).get("held_lines") or []
    eligible_lines = _eligible_compiled_lines(compiled)
    accepted = []
    rejected = []
    ic.set_clock(ic._fixture_clock())
    for offer_i, offer in enumerate(packet.get("offers") or []):
        if not isinstance(offer, dict):
            rejected.append({"offer": offer_i, "reason": "malformed"})
            continue
        commercial = _commercial_mismatch(packet, offer)
        if commercial:
            rejected.append({"offer": offer_i, "reason": commercial})
            continue
        supplier = _need_text(offer.get("supplier"))
        if not supplier:
            rejected.append({"offer": offer_i, "reason": "identity"})
            continue
        for line_i, line in enumerate(offer.get("lines") or []):
            sku = canonical_sku(line.get("sku"))
            joint = line.get("joint")
            offer_rev = _catalog_revision(line.get("revision") or line.get("catalog_revision"))
            compiled_line = _matching_buyer_line(eligible_lines, sku, joint, offer_rev, line)
            if compiled_line is None:
                known = next((ln for ln in compiled.get("lines") or [] if ln.get("sku") == sku), None)
                if known is None:
                    rejected.append({"offer": offer_i, "line": line_i, "reason": "identity"})
                elif sku in REVISION_COEXIST and (
                    _catalog_revision(known.get("revision")) is None or offer_rev is None
                ):
                    rejected.append({"offer": offer_i, "line": line_i, "reason": "revision"})
                elif known not in eligible_lines and not any(ln.get("sku") == sku for ln in eligible_lines):
                    rejected.append({"offer": offer_i, "line": line_i, "reason": "held"})
                else:
                    rejected.append({"offer": offer_i, "line": line_i, "reason": "identity"})
                continue
            buyer_rev = _catalog_revision(compiled_line.get("revision"))
            if sku in REVISION_COEXIST and (buyer_rev is None or offer_rev is None):
                rejected.append({"offer": offer_i, "line": line_i, "reason": "revision"})
                continue
            buyer_rec = _buyer_record(packet, compiled_line)
            offer_rec = _offer_record(packet, offer, line, compiled_line)
            if buyer_rec is None or offer_rec is None:
                rejected.append({"offer": offer_i, "line": line_i, "reason": "need_evidence"})
                continue
            offer_rec = _apply_buyer_gsxt(packet, supplier, offer, line, offer_rec)
            # Pairwise matcher assumes one supplier fills the line. A split offer
            # with capacity below demand can still be eligible if MOQ fits.
            demand = int(buyer_rec["quantity"])
            cap = offer_rec.get("capacity")
            moq = offer_rec.get("moq")
            if isinstance(cap, int) and isinstance(moq, int) and moq <= demand and cap < demand and cap >= moq:
                buyer_rec = dict(buyer_rec)
                buyer_rec["quantity"] = cap
            compared = ic.handle("compare", {"buyer_record": buyer_rec, "supplier_record": offer_rec})
            if compared.get("outcome") != "match":
                rejected.append(
                    {
                        "offer": offer_i,
                        "line": line_i,
                        "reason": (compared.get("reasons") or ["mismatch"])[0],
                        "outcome": compared.get("outcome"),
                    }
                )
                continue
            accepted.append(
                {
                    "supplier": supplier,
                    "sku": sku,
                    "capacity": int(line["capacity"]),
                    "moq": int(line.get("moq", 1)),
                    "unit_cents": int(line["unit_cents"]),
                    "freight_cents": int(offer["freight_cents"]),
                    "joint": joint or compiled_line.get("joint"),
                    "revision": buyer_rev,
                    "identity": _compiled_identity(compiled_line),
                }
            )
    return {"accepted": accepted, "rejected": rejected, "held": held}


def _solver_lines(compiled: dict[str, Any]) -> list[dict[str, Any]]:
    eligible = _eligible_compiled_lines(compiled)
    if _distinct_sku_specs(eligible):
        return []
    merged: dict[str, int] = {}
    order: list[str] = []
    for row in eligible:
        sku = row["sku"]
        if sku not in merged:
            order.append(sku)
            merged[sku] = 0
        merged[sku] += int(row["qty"])
    return [{"sku": sku, "quantity": merged[sku]} for sku in order]


def _allocation_identity(compiled: dict[str, Any]) -> dict[str, dict[str, Any]]:
    meta: dict[str, dict[str, Any]] = {}
    for line in _eligible_compiled_lines(compiled):
        meta[line["sku"]] = {
            "revision": _catalog_revision(line.get("revision")),
            "joint": line.get("joint"),
            "voltage_v": (line.get("voltage") or {}).get("value_v"),
            "ratio": _compiled_ratio(line),
        }
    return meta


def _stamp_plan_identity(plan: dict[str, Any], compiled: dict[str, Any]) -> dict[str, Any]:
    meta = _allocation_identity(compiled)
    stamped = dict(plan)
    allocations = []
    for row in plan.get("allocations") or []:
        item = dict(row)
        extra = meta.get(item.get("sku")) or {}
        if extra.get("revision") is not None:
            item["revision"] = extra["revision"]
        if extra.get("joint"):
            item["joint"] = extra["joint"]
        if extra.get("voltage_v") is not None:
            item["voltage_v"] = extra["voltage_v"]
        if extra.get("ratio"):
            item["ratio"] = extra["ratio"]
        allocations.append(item)
    stamped["allocations"] = allocations
    return stamped


def check_invoice(plan: dict[str, Any], invoice: dict[str, Any], budget_cents: int) -> dict[str, Any]:
    if not isinstance(plan, dict) or not plan.get("feasible"):
        return {"ok": False, "reason": "no_plan"}
    if not isinstance(invoice, dict):
        return {"ok": False, "reason": "malformed"}
    if invoice.get("currency") != plan.get("currency"):
        return {"ok": False, "reason": "currency"}
    if invoice.get("destination") != plan.get("destination"):
        return {"ok": False, "reason": "destination"}
    if invoice.get("delivery_terms") != plan.get("delivery_terms"):
        return {"ok": False, "reason": "delivery_terms"}
    goods = 0
    freight_seen: dict[str, int] = {}
    planned_rows = list(plan.get("allocations") or [])
    planned = {}
    sku_keys = {}
    for row in planned_rows:
        sku = canonical_sku(row.get("sku"))
        rev = _catalog_revision(row.get("revision"))
        key = (row.get("supplier"), sku, rev or "")
        planned[key] = row
        sku_keys.setdefault((row.get("supplier"), sku), []).append(key)
    invoiced = {}
    for row in invoice.get("lines") or []:
        sku = canonical_sku(row.get("sku"))
        rev = _catalog_revision(row.get("revision"))
        supplier = row.get("supplier")
        if rev:
            key = (supplier, sku, rev)
        else:
            matches = sku_keys.get((supplier, sku))
            if not matches or len(matches) != 1:
                return {"ok": False, "reason": "line"}
            key = matches[0]
        invoiced[key] = invoiced.get(key, 0) + int(row.get("quantity") or 0)
        unit = row.get("unit_cents")
        if key not in planned or unit != planned[key]["unit_cents"]:
            return {"ok": False, "reason": "line"}
        planned_rev = _catalog_revision(planned[key].get("revision"))
        if rev and planned_rev and rev != planned_rev:
            return {"ok": False, "reason": "line"}
        goods += int(row["quantity"]) * int(unit)
    if invoiced != {key: row["quantity"] for key, row in planned.items()}:
        return {"ok": False, "reason": "quantity"}
    freight_rows = invoice.get("freight") or []
    for row in freight_rows:
        supplier = row.get("supplier")
        amount = row.get("freight_cents")
        if supplier in freight_seen:
            return {"ok": False, "reason": "freight_duplicate"}
        freight_seen[supplier] = amount
    used = set(plan.get("suppliers_used") or [])
    if set(freight_seen) != used:
        return {"ok": False, "reason": "freight_supplier"}
    if int(invoice.get("freight_cents") or -1) != int(plan.get("freight_cents") or -2):
        return {"ok": False, "reason": "freight"}
    if sum(int(v) for v in freight_seen.values()) != int(plan.get("freight_cents") or -2):
        return {"ok": False, "reason": "freight"}
    total = goods + int(plan.get("freight_cents") or 0)
    if int(invoice.get("goods_cents") or -1) != goods:
        return {"ok": False, "reason": "goods"}
    if int(invoice.get("total_cents") or -1) != total:
        return {"ok": False, "reason": "total"}
    if total != int(plan.get("cost_cents") or -2):
        return {"ok": False, "reason": "plan_mismatch"}
    if total > budget_cents:
        return {"ok": False, "reason": "overspend"}
    return {"ok": True, "reason": "booked"}


def verify_evidence(packet: dict[str, Any]) -> dict[str, Any] | None:
    envelope = packet.get("envelope")
    if envelope is None:
        return None
    payload = {
        "envelope": envelope,
        "trusted_keys": packet.get("trusted_keys") or [],
        "fresh_pins": packet.get("fresh_pins"),
    }
    if packet.get("bind"):
        payload["bind"] = packet["bind"]
    return ms.handle("verify", payload)


def run_packet(packet: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(packet, dict):
        return _refuse("refused", "Supply a JSON object.")
    problem = _validate_packet(packet)
    if problem:
        return _refuse("refused", problem)
    compiled = _compile_lines(packet)
    if not compiled.get("ok"):
        return _refuse(
            "refused",
            "The parts list was refused. Check identity, quantity, revision, and units.",
            private={"compile": compiled},
        )
    evidence = verify_evidence(packet)
    evidence_ok = None if evidence is None else bool(evidence.get("ok"))
    if evidence is not None and not evidence.get("ok"):
        return _refuse(
            "evidence_rejected",
            "The evidence report did not verify against the pinned keys.",
            evidence_ok=False,
            private={"compile": compiled, "evidence": evidence},
        )
    held_count = len(compiled.get("solver_handoff", {}).get("held_lines") or [])
    eligible_lines = _eligible_compiled_lines(compiled)
    question = "Confirm exact identity, quantity, revision, currency, destination, and delivery terms."
    if held_count:
        return _refuse(
            "held",
            "Name the missing revision or other held field before comparing offers.",
            held_line_count=held_count,
            evidence_ok=evidence_ok,
            private={"compile": compiled, "evidence": evidence},
        )
    if _packet_distinct_sku_specs(packet) or _distinct_sku_specs(eligible_lines):
        return _refuse(
            "held",
            "Clarify lines that share a part code but not the same specification before comparing offers.",
            held_line_count=max(held_count, 2),
            evidence_ok=evidence_ok,
            private={"compile": compiled, "evidence": evidence},
        )
    if _buyer_ratio_mismatch(packet, compiled):
        return _refuse(
            "held",
            "Name the catalog ratio for each line before comparing offers.",
            held_line_count=max(held_count, 1),
            evidence_ok=evidence_ok,
            private={"compile": compiled, "evidence": evidence},
        )
    matched = _match_offers(packet, compiled)
    solver_lines = _solver_lines(compiled)
    if not solver_lines:
        return _refuse(
            "held",
            "Name the missing revision or other held field before comparing offers.",
            held_line_count=held_count,
            rejected_offer_count=len(matched["rejected"]),
            evidence_ok=evidence_ok,
            private={"compile": compiled, "match": matched, "evidence": evidence},
        )
    if _offer_conflicts(matched["accepted"]):
        return _refuse(
            "held",
            "Clarify repeated supplier rows that do not share the same price, capacity, or freight.",
            held_line_count=held_count,
            rejected_offer_count=len(matched["rejected"]),
            evidence_ok=evidence_ok,
            private={"compile": compiled, "match": matched, "evidence": evidence},
        )
    if not matched["accepted"]:
        return _refuse(
            "no_compatible_offer",
            "No offer matched the exact SKU, revision, currency, destination, units, and delivery terms.",
            held_line_count=held_count,
            rejected_offer_count=len(matched["rejected"]),
            evidence_ok=evidence_ok,
            private={"compile": compiled, "match": matched, "evidence": evidence},
        )
    # Keep identical supplier rows once. Conflicting economics were held above.
    catalog = []
    seen = set()
    for row in matched["accepted"]:
        key = (row["supplier"], row["sku"], row.get("revision") or "")
        if key in seen:
            continue
        seen.add(key)
        catalog.append(
            {
                "supplier": row["supplier"],
                "sku": row["sku"],
                "capacity": row["capacity"],
                "moq": row["moq"],
                "unit_cents": row["unit_cents"],
                "freight_cents": row["freight_cents"],
            }
        )
    budget = int(packet["buyer"]["budget_cents"])
    plan = shipping.allocate(solver_lines, catalog, budget, time_limit_s=float(packet.get("time_limit_s") or 5))
    plan = _stamp_plan_identity(plan, compiled)
    invoice_ok = None
    invoice_check = None
    if packet.get("invoice") is not None:
        plan_for_invoice = dict(plan)
        plan_for_invoice["currency"] = packet["buyer"]["currency"]
        plan_for_invoice["destination"] = packet["buyer"]["destination"]
        plan_for_invoice["delivery_terms"] = packet["buyer"]["delivery_terms"]
        invoice_check = check_invoice(plan_for_invoice, packet["invoice"], budget)
        invoice_ok = bool(invoice_check.get("ok"))
        if not invoice_ok:
            public = _refuse(
                "invoice_rejected",
                "The invoice does not match the local plan, freight, or approved budget.",
                held_line_count=held_count,
                rejected_offer_count=len(matched["rejected"]),
                evidence_ok=evidence_ok,
                invoice_ok=False,
                private={"compile": compiled, "match": matched, "plan": plan, "invoice": invoice_check, "evidence": evidence},
            )
            public["feasible"] = bool(plan.get("feasible"))
            public["supplier_count"] = len(plan.get("suppliers_used") or [])
            public["line_count"] = len(plan.get("allocations") or [])
            return public
    public_ok = bool(plan.get("feasible")) and (invoice_ok is not False)
    status = plan.get("status") if plan.get("feasible") else plan.get("status") or "infeasible"
    if plan.get("feasible") and int(plan.get("cost_cents") or 0) > budget:
        return _refuse("overspend", "The plan would exceed the named approved budget.", private={"plan": plan})
    return {
        "ok": public_ok,
        "schema": SCHEMA,
        "status": status,
        "feasible": bool(plan.get("feasible")),
        "optimal": bool(plan.get("optimal")),
        "supplier_count": len(plan.get("suppliers_used") or []),
        "line_count": len(solver_lines),
        "within_budget": bool(plan.get("feasible")) and int(plan.get("cost_cents") or 0) <= budget,
        "held_line_count": held_count,
        "rejected_offer_count": len(matched["rejected"]),
        "evidence_ok": evidence_ok,
        "invoice_ok": invoice_ok,
        "question": (
            "Review the local plan. No order is released until book-keeping and supplier consent."
            if plan.get("feasible")
            else _public_question(str(status), question)
        ),
        "limits": _limits(),
        "private": {
            "compile": compiled,
            "match": matched,
            "plan": plan,
            "invoice": invoice_check,
            "evidence": evidence,
            "catalog": catalog,
            "solver_lines": solver_lines,
        },
    }


def disclose(pair: str, nonce: str) -> dict[str, Any]:
    result = ic.handle("reveal", {"pair": pair, "nonce": nonce})
    if not result.get("ok"):
        return public_view(
            _refuse("consent_required", "Private disclosure needs authenticated approval from both sides.")
        )
    return {"ok": True, "schema": SCHEMA, "status": "revealed_local", "private": result}


def sample_packet() -> dict[str, Any]:
    path = Path(__file__).resolve().parent / "sample.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _read_json(path: str) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError):
        raise ValueError("unreadable") from None


def write_private_json(path: str, value: Any) -> None:
    dest = Path(path)
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
    fd = os.open(str(dest), flags, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            fd = -1
            handle.write(json.dumps(value, indent=2, sort_keys=True) + "\n")
        os.chmod(dest, 0o600)
    except Exception:
        if fd >= 0:
            os.close(fd)
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="offline parts compare and freight allocation")
    parser.add_argument("operation", choices=["sample", "run", "invoice", "verify"])
    parser.add_argument("--input", default=None)
    parser.add_argument("--private-out", default=None)
    parser.add_argument("--plan", default=None)
    parser.add_argument("--invoice", default=None)
    args = parser.parse_args(argv)
    try:
        if args.operation == "sample":
            result = run_packet(sample_packet())
            json.dump(public_view(result), sys.stdout, indent=2, sort_keys=True)
            sys.stdout.write("\n")
            return 0 if result.get("ok") else 2
        if args.operation == "run":
            if args.private_out and Path(args.private_out).exists():
                sys.stderr.write("Private output path already exists.\n")
                return 2
            packet = sample_packet() if not args.input else _read_json(args.input)
            result = run_packet(packet)
            if args.private_out:
                write_private_json(args.private_out, result.get("private") or {})
            json.dump(public_view(result), sys.stdout, indent=2, sort_keys=True)
            sys.stdout.write("\n")
            return 0 if result.get("ok") else 2
        if args.operation == "invoice":
            if not args.plan or not args.invoice:
                sys.stderr.write("invoice needs --plan and --invoice\n")
                return 2
            plan = _read_json(args.plan)
            invoice = _read_json(args.invoice)
            budget = int(plan.get("budget_cents") or 0)
            checked = check_invoice(plan, invoice, budget)
            json.dump({"ok": checked["ok"], "status": checked["reason"], "schema": SCHEMA}, sys.stdout, indent=2, sort_keys=True)
            sys.stdout.write("\n")
            return 0 if checked["ok"] else 2
        if args.operation == "verify":
            packet = _read_json(args.input) if args.input else {}
            result = verify_evidence(packet) or {"ok": False, "verdict": "fail"}
            public = {
                "ok": bool(result.get("ok")),
                "status": result.get("verdict"),
                "schema": SCHEMA,
                "question": "Pin the issuer public key before trusting a report.",
            }
            json.dump(public, sys.stdout, indent=2, sort_keys=True)
            sys.stdout.write("\n")
            return 0 if public["ok"] else 2
        return 2
    except Exception:
        sys.stderr.write("The request was refused.\n")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
