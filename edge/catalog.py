"""Public SO101 and OpenArm records for Parts Desk."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).with_name("dataset.json")
PART_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,62}$")
MAX_TEXT = 256
BLOCKED_KEYS = {
    "bom",
    "raw_bom",
    "contact",
    "contacts",
    "email",
    "phone",
    "address",
    "wholesale",
    "signature",
    "signatures",
    "private_key",
    "password",
    "secret",
    "token",
    "api_key",
    "authorization",
}
ALLOWED_KEYS = {"catalog", "part_id", "operation", "text"}
PHRASE_MAP = {
    "show so101 leader parts": {"catalog": "so101"},
    "show openarm 2.0 parts": {"catalog": "openarm"},
    "show openarm parts": {"catalog": "openarm"},
}


def dataset_bytes() -> bytes:
    return DATA_PATH.read_bytes()


def dataset_sha256() -> str:
    return hashlib.sha256(dataset_bytes()).hexdigest()


def load_dataset() -> dict[str, Any]:
    data = json.loads(dataset_bytes().decode("utf-8"))
    if not isinstance(data, dict) or "parts" not in data or "catalogs" not in data:
        raise ValueError("public dataset is unreadable")
    return data


def quote_link() -> dict[str, str]:
    return {
        "offers": "/v1/offers",
        "contact": "contact@neomorphic.io",
    }


def _sources_for(data: dict[str, Any], source_ids: list[str]) -> list[dict[str, Any]]:
    by_id = {row["id"]: row for row in data.get("sources") or []}
    out = []
    for source_id in source_ids:
        row = by_id.get(source_id)
        if not row:
            continue
        out.append(
            {
                "id": row["id"],
                "issuer": row["issuer"],
                "kind": row["kind"],
                "url": row["url"],
                "sha256": row["sha256"],
                "quoted": row.get("quoted"),
            }
        )
    return out


def _alias_map(data: dict[str, Any]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for part_id, part in (data.get("parts") or {}).items():
        mapping[part_id.upper()] = part_id
        mapping[str(part.get("sku") or part_id).upper()] = part_id
        for alias in part.get("aliases") or []:
            mapping[str(alias).upper()] = part_id
    mapping["SO101"] = "so101"
    mapping["SO-101"] = "so101"
    mapping["OPENARM"] = "openarm"
    mapping["OPENARM-2.0"] = "openarm"
    mapping["OPENARM2"] = "openarm"
    return mapping


def resolve_id(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    raw = value.strip()
    if not raw or len(raw) > MAX_TEXT:
        return None
    compact = raw.replace(" ", "")
    if not PART_ID_RE.fullmatch(compact):
        return None
    data = load_dataset()
    return _alias_map(data).get(compact.upper()) or _alias_map(data).get(raw.upper())


def unknown_part() -> dict[str, Any]:
    data = load_dataset()
    return {
        "ok": False,
        "error": "unknown_part",
        "reason": "This identifier is not in the public SO101 or OpenArm records.",
        "examples": list(data.get("examples") or []),
        "dataset_sha256": dataset_sha256(),
        "dated": data.get("dated"),
    }


def invalid_input() -> dict[str, Any]:
    return {
        "ok": False,
        "error": "invalid_input",
        "reason": "Send a catalog name or a public part identifier.",
        "examples": load_dataset().get("examples"),
    }


def unsupported_input() -> dict[str, Any]:
    return {
        "ok": False,
        "error": "unsupported_input",
        "reason": "This service accepts a catalog name or a public part identifier.",
        "examples": load_dataset().get("examples"),
    }


def catalog_record(catalog_id: str) -> dict[str, Any]:
    data = load_dataset()
    catalog = (data.get("catalogs") or {}).get(catalog_id)
    if not isinstance(catalog, dict):
        return unknown_part()
    parts = []
    source_ids: list[str] = []
    for part_id in catalog.get("part_ids") or []:
        part = part_record(part_id)
        parts.append(part)
        for source_id in (data["parts"][part_id].get("source_ids") or []):
            if source_id not in source_ids:
                source_ids.append(source_id)
    return {
        "ok": True,
        "catalog": catalog_id,
        "title": catalog.get("title"),
        "dated": data.get("dated"),
        "dataset_sha256": dataset_sha256(),
        "decision": catalog.get("decision"),
        "question": catalog.get("question"),
        "distinctions": catalog.get("distinctions"),
        "parts": parts,
        "sources": _sources_for(data, source_ids),
        "quote": quote_link(),
        "notice": data.get("notice"),
    }


def part_record(part_id: str) -> dict[str, Any]:
    data = load_dataset()
    resolved = resolve_id(part_id) or (part_id if isinstance(part_id, str) else "")
    if resolved in (data.get("catalogs") or {}):
        return catalog_record(resolved)
    part = (data.get("parts") or {}).get(resolved)
    if not isinstance(part, dict):
        return unknown_part()
    catalog = data["catalogs"][part["catalog"]]
    return {
        "ok": True,
        "part_id": part["part_id"],
        "sku": part.get("sku") or part["part_id"],
        "catalog": part["catalog"],
        "dated": data.get("dated"),
        "dataset_sha256": dataset_sha256(),
        "role": part.get("role"),
        "qty_on_project_list": part.get("qty_on_project_list"),
        "voltage_v": part.get("voltage_v"),
        "revision": part.get("revision"),
        "ratio": part.get("ratio"),
        "mass_g": part.get("mass_g"),
        "mass_note": part.get("mass_note"),
        "torque": part.get("torque"),
        "cable_cm": part.get("cable_cm"),
        "supported": part.get("supported"),
        "decision": catalog.get("decision"),
        "question": catalog.get("question"),
        "sources": _sources_for(data, list(part.get("source_ids") or [])),
        "quote": quote_link(),
        "notice": data.get("notice"),
    }


def _blocked(payload: dict[str, Any]) -> bool:
    for key in payload:
        if str(key).strip().lower() in BLOCKED_KEYS:
            return True
    return False


def parse_request_text(text: str) -> dict[str, Any]:
    raw = (text or "").strip()
    if not raw:
        return {}
    if len(raw) > MAX_TEXT:
        return {"_parse_error": "too_long"}
    if raw.startswith("{"):
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            return {"_parse_error": "JSON request must be an object"}
        if isinstance(parsed, dict):
            return parsed
        return {"_parse_error": "JSON request must be an object"}
    phrase = PHRASE_MAP.get(raw.lower())
    if phrase:
        return dict(phrase)
    resolved = resolve_id(raw)
    if resolved:
        if resolved in {"so101", "openarm"}:
            return {"catalog": resolved}
        return {"part_id": resolved}
    return {"_parse_error": "Send a catalog name or a public part identifier."}


def handle_payload(payload: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, dict):
        return invalid_input()
    if payload.get("_parse_error"):
        return invalid_input()
    if _blocked(payload):
        return unsupported_input()
    extra = sorted(key for key in payload if key not in ALLOWED_KEYS and not str(key).startswith("_"))
    if extra:
        return unsupported_input()
    if payload.get("catalog"):
        catalog = payload.get("catalog")
        if not isinstance(catalog, str) or len(catalog) > MAX_TEXT:
            return invalid_input()
        resolved = resolve_id(catalog)
        if resolved in {"so101", "openarm"}:
            return catalog_record(resolved)
        return unknown_part()
    if payload.get("part_id") is not None:
        requested = payload.get("part_id")
        if not isinstance(requested, str) or len(requested) > MAX_TEXT:
            return invalid_input()
        resolved = resolve_id(requested)
        if resolved in {"so101", "openarm"}:
            return catalog_record(resolved)
        if resolved:
            return part_record(resolved)
        return unknown_part()
    if payload.get("text"):
        text = payload.get("text")
        if not isinstance(text, str):
            return invalid_input()
        return handle_payload(parse_request_text(text))
    if payload.get("operation"):
        operation = str(payload.get("operation")).strip().lower()
        if operation in {"so101", "openarm"}:
            return catalog_record(operation)
        return invalid_input()
    return invalid_input()
