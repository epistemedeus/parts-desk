"""Compare a public part label and quoted line fields to Parts Desk records.

Decision logic lives only in this module. The QwenPaw plugin and the stdin CLI
both call check_quoted_part. Records load from sibling catalog.py and
dataset.json copied at build time from epistemedeus/parts-desk
84c12216ae555a7fc4cd4aadfb8b75cf9b08fb42. Standard library only.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
PINNED_DATASET_SHA256 = "fbfdf895a066ca29e836274a2a9bf289b53b6cbcbf3ba94bd307b0819b566ad6"
PINNED_CATALOG_SHA256 = "8bb4faee8518306bfe3c16598c5dc5370dfdd91bd67ef3c65d7e4e9bf0b12cfd"
PARTS_DESK_COMMIT = "84c12216ae555a7fc4cd4aadfb8b75cf9b08fb42"
JOINT_SKU = {"J3": "DM-J4340P-2EC", "J4": "DM-J4340-2EC"}
SKU_JOINT = {sku: joint for joint, sku in JOINT_SKU.items()}
OPENARM_SKUS = frozenset(JOINT_SKU.values())
SO101_SKUS = frozenset({"ST-3215-C044", "ST-3215-C046"})
PUBLIC_SKUS = OPENARM_SKUS | SO101_SKUS
JOINT_TOKENS = frozenset({"J3", "J4", "JOINT3", "JOINT4"})
KNOWN_REVISIONS = {"V1.0": "V1.0", "V1.1": "V1.1"}
BLOCKED = {
    "bom", "raw_bom", "contact", "contacts", "email", "phone", "address",
    "price", "prices", "customer", "wholesale",
}
ALLOWED_TOP = {
    "label", "part_id", "quoted_sku", "sku", "joint", "target_joint",
    "revision", "ratio", "lines",
}
LINE_FIELDS = ("quoted_sku", "sku", "joint", "target_joint", "revision", "ratio", "label")
MAX_LINES = 8
MAX_TEXT = 256


def _locate_records() -> tuple[Path, Path]:
    sibling_catalog = HERE / "catalog.py"
    sibling_dataset = HERE / "dataset.json"
    if sibling_catalog.is_file() and sibling_dataset.is_file():
        return sibling_catalog, sibling_dataset
    service = HERE.parent.parent / "service"
    catalog = service / "catalog.py"
    dataset = service / "dataset.json"
    if catalog.is_file() and dataset.is_file():
        return catalog, dataset
    raise ValueError("pinned catalog.py and dataset.json are missing")


CATALOG_PATH, DATASET_PATH = _locate_records()


def _load_records():
    spec = importlib.util.spec_from_file_location(
        "parts_desk_qwenpaw_records",
        CATALOG_PATH,
    )
    if spec is None or spec.loader is None:
        raise ValueError("pinned catalog.py is missing")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


records = _load_records()


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_pinned_records() -> dict[str, str]:
    catalog_hash = file_sha256(CATALOG_PATH)
    dataset_hash = records.dataset_sha256()
    file_dataset_hash = file_sha256(DATASET_PATH)
    if catalog_hash != PINNED_CATALOG_SHA256:
        raise ValueError("catalog.py does not match the pinned Parts Desk file")
    if dataset_hash != PINNED_DATASET_SHA256 or file_dataset_hash != PINNED_DATASET_SHA256:
        raise ValueError("dataset.json does not match the pinned Parts Desk file")
    return {
        "catalog_sha256": catalog_hash,
        "dataset_sha256": dataset_hash,
        "parts_desk_commit": PARTS_DESK_COMMIT,
        "dated": records.load_dataset().get("dated"),
    }


def _text(value: Any) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        value = str(value)
    text = value.strip()
    if not text or len(text) > MAX_TEXT:
        return None
    return text


def _ratio_key(value: Any) -> str | None:
    text = _text(value)
    if not text:
        return None
    compact = text.lower().replace(" ", "").replace(":", "/").replace("gear", "")
    if compact in {"1/191", "191"}:
        return "1/191"
    if compact in {"1/147", "147"}:
        return "1/147"
    if compact in {"40/1", "40"}:
        return "40:1"
    return compact.replace(":", "/")


def _parse_revision(value: Any) -> tuple[str | None, str | None]:
    text = _text(value)
    if not text:
        return None, None
    compact = text.upper().replace(" ", "")
    if compact in {"UNKNOWN", "UNMARKED", "NONE", "OMITTED", "NA", "N/A"}:
        return None, None
    known = KNOWN_REVISIONS.get(compact)
    if known:
        return known, None
    return None, text


def _parse_joint(value: Any) -> tuple[str | None, str | None]:
    text = _text(value)
    if not text:
        return None, None
    compact = text.upper().replace(" ", "").replace("-", "")
    if compact in {"J3", "JOINT3"}:
        return "J3", None
    if compact in {"J4", "JOINT4"}:
        return "J4", None
    return None, text


def _blocked(payload: dict[str, Any]) -> bool:
    return any(str(key).strip().lower() in BLOCKED for key in payload)


def _resolve_label(value: Any) -> str | None:
    text = _text(value)
    if not text:
        return None
    return records.resolve_id(text)


def _resolve_quoted_sku(value: Any) -> tuple[str | None, str | None, bool]:
    """Return raw, resolved public SKU, unknown flag. Never invent a SKU."""
    text = _text(value)
    if not text:
        return None, None, False
    compact = text.upper().replace(" ", "").replace("-", "")
    if compact in JOINT_TOKENS:
        return text, None, True
    resolved = records.resolve_id(text)
    if resolved in PUBLIC_SKUS:
        return text, resolved, False
    return text, None, True


def _finding(code: str, en: str, zh: str, **extra: Any) -> dict[str, Any]:
    row = {"code": code, "en": en, "zh": zh}
    row.update(extra)
    return row


def _c046_contradiction() -> dict[str, Any]:
    return _finding(
        "c046_sheet_contradiction",
        "One public C046 sheet prints 1:191 on the cover and 1/147 in the gear-ratio row. The Seeed C046 sheet prints 1/147 on both. The project list asks for 1/147.",
        "一份公开的 C046 规格书封面写 1:191，减速比栏写 1/147。Seeed 的 C046 规格书两处都写 1/147。项目清单要求 1/147。",
        readings=[
            {"source_id": "c046-akizuki", "cover": "1/191", "table": "1/147"},
            {"source_id": "c046-seeed", "cover": "1/147", "table": "1/147"},
        ],
    )


def _torque_for_revision(part: dict[str, Any], revision: str | None) -> dict[str, Any] | None:
    if revision not in KNOWN_REVISIONS.values():
        return None
    torque = part.get("torque")
    if not isinstance(torque, dict):
        return None
    ratings = torque.get("ratings")
    if not isinstance(ratings, list):
        return None
    wanted = "V1.1" if revision == "V1.1" else "unlabeled-or-V1.0"
    for row in ratings:
        if row.get("revision_label") == wanted:
            return {
                "revision_label": row.get("revision_label"),
                "rated_n_m": row.get("rated_n_m"),
                "peak_n_m": row.get("peak_n_m"),
            }
    return None


def _public_values(part_id: str) -> dict[str, Any]:
    part = records.part_record(part_id)
    if not part.get("ok") or not part.get("part_id"):
        return {}
    return {
        "part_id": part["part_id"],
        "sku": part.get("sku"),
        "role": part.get("role"),
        "qty_on_project_list": part.get("qty_on_project_list"),
        "voltage_v": part.get("voltage_v"),
        "revision": part.get("revision"),
        "ratio": part.get("ratio"),
        "mass_g": part.get("mass_g"),
        "torque": part.get("torque"),
    }


def _sources_for_part(part_id: str) -> list[dict[str, Any]]:
    record = records.part_record(part_id)
    if not record.get("ok"):
        return []
    return list(record.get("sources") or [])


def _collect_sources(part_ids: list[str], catalog_id: str | None) -> list[dict[str, Any]]:
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    if catalog_id in {"so101", "openarm"}:
        record = records.catalog_record(catalog_id)
        for row in record.get("sources") or []:
            if row.get("id") not in seen:
                seen.add(row["id"])
                out.append(row)
        return out
    for part_id in part_ids:
        for row in _sources_for_part(part_id):
            if row.get("id") not in seen:
                seen.add(row["id"])
                out.append(row)
    return out


def _base_result(**fields: Any) -> dict[str, Any]:
    pins = verify_pinned_records()
    out = {
        "ok": True,
        "offline": True,
        "dataset_sha256": pins["dataset_sha256"],
        "catalog_sha256": pins["catalog_sha256"],
        "parts_desk_commit": pins["parts_desk_commit"],
        "dated": pins["dated"],
    }
    out.update(fields)
    return out


def _refuse(reason_en: str, reason_zh: str, **extra: Any) -> dict[str, Any]:
    pins = verify_pinned_records()
    out = {
        "ok": False,
        "offline": True,
        "decision": "need_public_label",
        "comparison": "incomplete",
        "lot_confirmation": "not_applicable",
        "next_action": {
            "en": "Send a public part label such as ST-3215-C046 or DM-J4340P-2EC.",
            "zh": "请提供公开型号，例如 ST-3215-C046 或 DM-J4340P-2EC。",
        },
        "reason": {"en": reason_en, "zh": reason_zh},
        "question": {
            "en": "Please send the public part code printed on the motor or the kit line.",
            "zh": "请提供电机或套件行上印刷的公开型号。",
        },
        "dataset_sha256": pins["dataset_sha256"],
        "examples": records.load_dataset().get("examples"),
    }
    out.update(extra)
    return out


def _normalize_line(raw: dict[str, Any], fallback_label: str | None) -> dict[str, Any]:
    quoted_raw, quoted_sku, unknown_sku = _resolve_quoted_sku(raw.get("quoted_sku") or raw.get("sku"))
    joint, unknown_joint = _parse_joint(raw.get("joint") or raw.get("target_joint"))
    revision, unrecognized_revision = _parse_revision(raw.get("revision"))
    return {
        "quoted_sku_raw": quoted_raw,
        "quoted_sku": quoted_sku,
        "unknown_quoted_sku": unknown_sku,
        "joint": joint,
        "unknown_joint": unknown_joint,
        "revision": revision,
        "revision_raw": _text(raw.get("revision")),
        "unrecognized_revision": unrecognized_revision,
        "ratio": _ratio_key(raw.get("ratio")),
        "ratio_raw": _text(raw.get("ratio")),
        "label": _text(raw.get("label") or fallback_label),
    }


def _label_part_id(label_record: dict[str, Any], label: str | None) -> str | None:
    if label_record.get("part_id") in PUBLIC_SKUS:
        return str(label_record["part_id"])
    resolved = _resolve_label(label) if label else None
    if resolved in PUBLIC_SKUS:
        return resolved
    return None


def _line_findings(
    line: dict[str, Any],
    label_part: str | None,
    quote_mode: bool,
) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    quoted = line.get("quoted_sku")
    quoted_raw = line.get("quoted_sku_raw")
    joint = line.get("joint")
    revision = line.get("revision")
    ratio = line.get("ratio")
    expected = JOINT_SKU.get(joint) if joint in JOINT_SKU else None
    label_joint = SKU_JOINT.get(label_part) if label_part else None

    if quote_mode and not quoted_raw:
        findings.append(_finding(
            "missing_quoted_sku",
            "This quoted line has no SKU. A public label is a lookup, not an offer.",
            "当前报价行没有型号。公开标签只能用于查询，不能当作报价。",
            joint=joint,
        ))
    if line.get("unknown_quoted_sku"):
        findings.append(_finding(
            "unknown_quoted_sku",
            f"Quoted SKU {quoted_raw} is not a public SO101 or OpenArm 2.0 motor code.",
            f"报价型号 {quoted_raw} 不是公开的 SO101 或 OpenArm 2.0 电机型号。",
            quoted_sku_raw=quoted_raw,
            joint=joint,
        ))
        return findings
    if line.get("unknown_joint"):
        findings.append(_finding(
            "unknown_joint",
            f"Joint {line.get('unknown_joint')} is not J3 or J4 on the OpenArm 2.0 BOM.",
            f"关节 {line.get('unknown_joint')} 不是 OpenArm 2.0 物料清单中的 J3 或 J4。",
            unknown_joint=line.get("unknown_joint"),
            quoted_sku=quoted,
        ))
    if quote_mode and quoted in OPENARM_SKUS and not joint and not line.get("unknown_joint"):
        findings.append(_finding(
            "missing_target",
            "The quoted OpenArm line names a motor but not the target joint J3 or J4.",
            "该 OpenArm 报价行写了电机型号，但未写目标关节 J3 或 J4。",
            quoted_sku=quoted,
        ))
    if label_part and joint and label_joint and joint != label_joint:
        findings.append(_finding(
            "target_contradicts_label",
            f"The part label maps to {label_joint} {label_part}. The quoted target is {joint}.",
            f"型号标签对应 {label_joint} {label_part}。报价目标关节是 {joint}。",
            label_part=label_part,
            joint=joint,
        ))
    if label_part and quoted and quoted != label_part and label_part in PUBLIC_SKUS:
        findings.append(_finding(
            "alias_conflict",
            f"The label resolves to {label_part}. The quoted SKU resolves to {quoted}.",
            f"标签对应 {label_part}。报价型号对应 {quoted}。",
            label_part=label_part,
            quoted_sku=quoted,
        ))
    if joint == "J3" and quoted == "DM-J4340-2EC":
        findings.append(_finding(
            "missing_p",
            "J3 on the OpenArm 2.0 BOM is DM-J4340P-2EC. The quoted line drops the P.",
            "OpenArm 2.0 物料清单中 J3 为 DM-J4340P-2EC。当前报价行缺少字母 P。",
            expected_sku="DM-J4340P-2EC",
            quoted_sku=quoted,
            joint="J3",
        ))
    if joint == "J4" and quoted == "DM-J4340P-2EC":
        findings.append(_finding(
            "extra_p",
            "J4 on the OpenArm 2.0 BOM is DM-J4340-2EC. The quoted line adds a P.",
            "OpenArm 2.0 物料清单中 J4 为 DM-J4340-2EC。当前报价行多了字母 P。",
            expected_sku="DM-J4340-2EC",
            quoted_sku=quoted,
            joint="J4",
        ))
    if expected and quoted and quoted != expected and not any(f["code"] in {"missing_p", "extra_p"} for f in findings):
        findings.append(_finding(
            "sku_mismatch",
            f"Quoted SKU {quoted} does not match the public line {expected}.",
            f"报价型号 {quoted} 与公开行 {expected} 不一致。",
            expected_sku=expected,
            quoted_sku=quoted,
        ))
    if quoted in OPENARM_SKUS and line.get("unrecognized_revision"):
        findings.append(_finding(
            "unrecognized_revision",
            f"Quoted revision {line.get('unrecognized_revision')} is not a held V1.0 or V1.1 rating.",
            f"报价版本 {line.get('unrecognized_revision')} 不是已收录的 V1.0 或 V1.1 额定值。",
            quoted_revision=line.get("unrecognized_revision"),
            quoted_sku=quoted,
            joint=joint,
        ))
    elif quoted in OPENARM_SKUS and revision is None and not line.get("unrecognized_revision"):
        findings.append(_finding(
            "omitted_revision",
            "The OpenArm 2.0 BOM does not name a hardware revision. This quoted line also omits the revision.",
            "OpenArm 2.0 物料清单未写硬件版本。当前报价行也未写版本。",
            quoted_sku=quoted,
            joint=joint,
        ))
    check_sku = quoted
    if check_sku == "ST-3215-C046":
        findings.append(_c046_contradiction())
        if line.get("revision_raw"):
            findings.append(_finding(
                "c046_revision_unlisted",
                f"Public C046 records do not name a hardware revision. The quote writes {line.get('revision_raw')}.",
                f"公开的 C046 记录未写硬件版本。报价写了 {line.get('revision_raw')}。",
                quoted_revision=line.get("revision_raw"),
            ))
        if ratio and ratio != "1/147":
            findings.append(_finding(
                "ratio_mismatch",
                f"The project list asks for C046 at 1/147. The quoted ratio is {ratio}.",
                f"项目清单要求 C046 减速比为 1/147。报价减速比为 {ratio}。",
                project_claim="1/147",
                quoted_ratio=ratio,
            ))
    if check_sku == "ST-3215-C044" and ratio and ratio != "1/191":
        findings.append(_finding(
            "ratio_mismatch",
            f"Both public C044 sheets print 1/191. The quoted ratio is {ratio}.",
            f"两份公开的 C044 规格书都写 1/191。报价减速比为 {ratio}。",
            project_claim="1/191",
            quoted_ratio=ratio,
        ))
    if check_sku in OPENARM_SKUS and ratio and ratio != "40:1":
        findings.append(_finding(
            "ratio_mismatch",
            f"Public DAMIAO pages list 40:1. The quoted ratio is {ratio}.",
            f"公开的达妙页面写 40:1。报价减速比为 {ratio}。",
            project_claim="40:1",
            quoted_ratio=ratio,
        ))
    return findings


def _offer_key(line: dict[str, Any]) -> tuple[Any, ...]:
    return (
        line.get("quoted_sku") or line.get("quoted_sku_raw"),
        line.get("joint") or line.get("unknown_joint"),
        line.get("revision") or line.get("unrecognized_revision") or line.get("revision_raw"),
        line.get("ratio"),
    )


def _set_findings(lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    by_joint: dict[str, list[dict[str, Any]]] = {}
    for line in lines:
        joint = line.get("joint")
        if joint in JOINT_SKU:
            by_joint.setdefault(joint, []).append(line)
    for joint, group in by_joint.items():
        keys = {_offer_key(line) for line in group}
        if len(group) > 1 and len(keys) > 1:
            findings.append(_finding(
                "duplicate_joint",
                f"Two quoted lines name {joint} with different SKU, revision or ratio.",
                f"两条报价行都写了 {joint}，但型号、版本或减速比不一致。",
                joint=joint,
                offers=[
                    {
                        "quoted_sku": line.get("quoted_sku") or line.get("quoted_sku_raw"),
                        "revision": line.get("revision") or line.get("revision_raw"),
                        "ratio": line.get("ratio"),
                    }
                    for line in group
                ],
            ))
    j3_rows = by_joint.get("J3") or []
    j4_rows = by_joint.get("J4") or []
    j3 = j3_rows[-1] if j3_rows else None
    j4 = j4_rows[-1] if j4_rows else None
    if j3 and j4 and not any(row["code"] == "duplicate_joint" for row in findings):
        if j3.get("quoted_sku") == "DM-J4340-2EC" and j4.get("quoted_sku") == "DM-J4340P-2EC":
            findings.append(_finding(
                "reversal",
                "The quote reverses the OpenArm suffixes: J3 is DM-J4340-2EC and J4 is DM-J4340P-2EC.",
                "报价把 OpenArm 后缀对调了：J3 写成 DM-J4340-2EC，J4 写成 DM-J4340P-2EC。",
                quoted_J3=j3.get("quoted_sku"),
                quoted_J4=j4.get("quoted_sku"),
            ))
        known = [line for line in (j3, j4) if line.get("quoted_sku") in OPENARM_SKUS]
        unknown = [line for line in (j3, j4) if line.get("unknown_quoted_sku") or not line.get("quoted_sku")]
        if known and unknown:
            findings.append(_finding(
                "mixed_known_unknown",
                "One OpenArm line names a public motor and the other does not.",
                "一条 OpenArm 报价行写了公开电机型号，另一条没有。",
            ))
        revs = {line.get("revision") for line in (j3, j4)}
        named = {rev for rev in revs if rev}
        unrecognized = [line.get("unrecognized_revision") for line in (j3, j4) if line.get("unrecognized_revision")]
        if len(named) > 1:
            findings.append(_finding(
                "mixed_revision",
                "The two OpenArm lines name different revisions. Ask for one printed revision on each motor.",
                "两条 OpenArm 报价行写了不同版本。请分别确认每台电机上印刷的版本。",
                revisions=sorted(named),
            ))
        if (j3.get("revision") and not j4.get("revision") and not j4.get("unrecognized_revision")) or (
            j4.get("revision") and not j3.get("revision") and not j3.get("unrecognized_revision")
        ):
            findings.append(_finding(
                "mixed_revision",
                "One OpenArm line names a revision and the other omits it.",
                "一条 OpenArm 报价行写了版本，另一条未写。",
            ))
        if unrecognized and named:
            findings.append(_finding(
                "mixed_revision",
                "One OpenArm line names a held revision and the other names an unrecognized revision.",
                "一条 OpenArm 报价行写了已收录版本，另一条写了未收录版本。",
            ))
    return findings


def _buried_findings(payload: dict[str, Any], lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if payload.get("lines") is None:
        return []
    top = {key: payload.get(key) for key in ("quoted_sku", "sku", "joint", "target_joint", "revision", "ratio") if payload.get(key) not in (None, "")}
    if not top:
        return []
    top_line = _normalize_line(top, _text(payload.get("label") or payload.get("part_id")))
    top_key = _offer_key(top_line)
    if any(_offer_key(line) == top_key for line in lines):
        return []
    return [_finding(
        "buried_top_level",
        "Top-level quote fields are not the same offer as the lines array. Both must stay visible.",
        "顶层报价字段与 lines 中的报价不一致。两处内容都要保留，不能忽略。",
        top_level={
            "quoted_sku": top_line.get("quoted_sku_raw"),
            "joint": top_line.get("joint") or top_line.get("unknown_joint"),
            "revision": top_line.get("revision_raw"),
            "ratio": top_line.get("ratio_raw"),
        },
    )]


HOLD_CODES = {
    "reversal", "missing_p", "extra_p", "sku_mismatch", "unknown_quoted_sku",
    "missing_quoted_sku", "unknown_joint", "missing_target", "target_contradicts_label",
    "alias_conflict", "duplicate_joint", "buried_top_level", "mixed_known_unknown",
    "ratio_mismatch", "mixed_revision", "unrecognized_revision", "c046_revision_unlisted",
}


def _decision_for(findings: list[dict[str, Any]], lines: list[dict[str, Any]], label_record: dict[str, Any], quote_mode: bool) -> str:
    codes = {row["code"] for row in findings}
    if "reversal" in codes:
        return "hold_reversal"
    if "duplicate_joint" in codes:
        return "hold_duplicate_joint"
    if "missing_p" in codes or "extra_p" in codes:
        return "hold_missing_p"
    if "buried_top_level" in codes:
        return "hold_buried_quote"
    if "missing_quoted_sku" in codes:
        return "hold_missing_sku"
    if "unknown_joint" in codes or "missing_target" in codes or "target_contradicts_label" in codes:
        return "hold_target"
    if "alias_conflict" in codes or "sku_mismatch" in codes or "unknown_quoted_sku" in codes or "mixed_known_unknown" in codes:
        return "hold_quoted_substitution"
    if "ratio_mismatch" in codes:
        return "hold_ratio_mismatch"
    if "unrecognized_revision" in codes or "c046_revision_unlisted" in codes:
        return "hold_unrecognized_revision"
    if "mixed_revision" in codes:
        return "hold_mixed_revision"
    if "omitted_revision" in codes:
        return "ask_supplier_revision"
    if "c046_sheet_contradiction" in codes:
        return "ask_supplier"
    if not quote_mode:
        return str(label_record.get("decision") or "ask_supplier")
    quoted_openarm = [line for line in lines if (line.get("quoted_sku") or "") in OPENARM_SKUS]
    named = quoted_openarm and all(line.get("revision") in KNOWN_REVISIONS.values() and line.get("joint") in JOINT_SKU for line in quoted_openarm)
    blocked = codes & HOLD_CODES
    if quoted_openarm and named and not blocked:
        return "confirm_named_revision"
    if label_record.get("decision"):
        return str(label_record.get("decision"))
    return "ask_supplier"


def _comparison(decision: str, quote_mode: bool, findings: list[dict[str, Any]]) -> str:
    if not quote_mode:
        return "lookup"
    codes = {row["code"] for row in findings}
    if codes & HOLD_CODES or decision.startswith("hold_"):
        return "technical_mismatch"
    if decision in {"ask_supplier_revision", "ask_supplier"}:
        return "incomplete"
    if decision == "confirm_named_revision":
        return "technical_match"
    return "incomplete"


def _lot_confirmation(decision: str, quote_mode: bool) -> str:
    if not quote_mode:
        return "not_applicable"
    if decision == "confirm_named_revision":
        return "required"
    if decision.startswith("hold_"):
        return "blocked"
    return "required"


def _next_action(decision: str, findings: list[dict[str, Any]], lines: list[dict[str, Any]]) -> dict[str, str]:
    if decision == "hold_reversal":
        return {
            "en": "Hold the order. Ask the supplier to keep J3 as DM-J4340P-2EC and J4 as DM-J4340-2EC on separate lines.",
            "zh": "先不要下单。请供应商把 J3 保持为 DM-J4340P-2EC、J4 保持为 DM-J4340-2EC，并分成两行。",
        }
    if decision == "hold_missing_p":
        return {
            "en": "Hold the order. Ask the supplier to restore the missing or extra P so J3 stays DM-J4340P-2EC and J4 stays DM-J4340-2EC.",
            "zh": "先不要下单。请供应商补回或去掉字母 P，使 J3 仍为 DM-J4340P-2EC、J4 仍为 DM-J4340-2EC。",
        }
    if decision == "hold_duplicate_joint":
        return {
            "en": "Hold the order. Ask the supplier which SKU, revision and ratio belong on the duplicated joint line.",
            "zh": "先不要下单。请供应商说明重复关节行上应保留的型号、版本和减速比。",
        }
    if decision == "hold_buried_quote":
        return {
            "en": "Hold the order. Ask the supplier to put every quoted SKU, joint, revision and ratio on the line list, with no conflicting top-level fields.",
            "zh": "先不要下单。请供应商把每个报价型号、关节、版本和减速比都写在报价行里，顶层字段不得与行内容冲突。",
        }
    if decision == "hold_missing_sku":
        return {
            "en": "Hold the order. Ask the supplier to write the public SKU on each quoted line. A label alone is not an offer.",
            "zh": "先不要下单。请供应商在每条报价行写明公开型号。仅有标签不能当作报价。",
        }
    if decision == "hold_target":
        return {
            "en": "Hold the order. Ask the supplier to name J3 or J4 on each OpenArm line and keep that target consistent with the part label.",
            "zh": "先不要下单。请供应商在每条 OpenArm 报价行写明 J3 或 J4，并与型号标签保持一致。",
        }
    if decision == "hold_quoted_substitution":
        return {
            "en": "Hold the order. Ask the supplier to quote the public part named in the question. Keep the supplied code in the reply.",
            "zh": "先不要下单。请供应商按问句中的公开型号重新报价，并保留报价里原来的型号。",
        }
    if decision == "hold_ratio_mismatch":
        return {
            "en": "Hold the order. Ask the supplier which ratio is printed on the units to ship.",
            "zh": "先不要下单。请供应商写明拟发货实物上的减速比。",
        }
    if decision == "hold_unrecognized_revision":
        return {
            "en": "Hold the order. Ask the supplier to write V1.0 or V1.1 if that is the revision printed on the motor. Do not map an unknown revision onto a held rating.",
            "zh": "先不要下单。请供应商写明电机上实际印刷的版本；只有 V1.0 或 V1.1 对应已收录额定值。不要把未知版本套到已有额定值上。",
        }
    if decision == "hold_mixed_revision":
        return {
            "en": "Hold the order. Ask the supplier to write the revision printed on each motor.",
            "zh": "先不要下单。请供应商写明每台电机上印刷的版本。",
        }
    if decision == "ask_supplier_revision":
        return {
            "en": "Ask the supplier which revision is printed on each OpenArm motor before ordering. Unlabeled or V1.0 pages list 9 N.m rated and 27 N.m peak. V1.1 pages list 12 N.m rated and 40 N.m peak.",
            "zh": "下单前请供应商写明每台 OpenArm 电机上的版本。未标版本或 V1.0 页面写额定 9 N.m、峰值 27 N.m。V1.1 页面写额定 12 N.m、峰值 40 N.m。",
        }
    if decision == "confirm_named_revision":
        revs = sorted({line.get("revision") for line in lines if line.get("revision")})
        named = revs[0] if len(revs) == 1 else ",".join(revs)
        en_bits, zh_bits = _named_openarm_bits(lines)
        named_en = " and ".join(en_bits) if en_bits else "the quoted motors"
        named_zh = "、".join(zh_bits) if zh_bits else "已报价电机"
        if named == "V1.1":
            return {
                "en": f"The quote names {named_en} at V1.1. Confirm that V1.1 is printed on each of those motors. Public V1.1 pages list 12 N.m rated and 40 N.m peak.",
                "zh": f"报价写明 {named_zh}，版本为 V1.1。请确认这些电机铭牌上印有 V1.1。公开的 V1.1 页面写额定 12 N.m、峰值 40 N.m。",
            }
        return {
            "en": f"The quote names {named_en} at {named}. Confirm that {named} is printed on each of those motors. Unlabeled or V1.0 pages list 9 N.m rated and 27 N.m peak.",
            "zh": f"报价写明 {named_zh}，版本为 {named}。请确认这些电机铭牌上印有该版本。未标版本或 V1.0 页面写额定 9 N.m、峰值 27 N.m。",
        }
    if decision == "ask_supplier":
        return {
            "en": "Ask the supplier the question below before ordering. Keep the C046 cover and gear-table contradiction in the question.",
            "zh": "下单前先把下面的问题发给供应商。问句中保留 C046 封面与减速比栏不一致这一点。",
        }
    return {
        "en": "Ask the supplier to confirm the public SKU, ratio and revision printed on the units to ship.",
        "zh": "请供应商确认拟发货实物上印刷的公开型号、减速比和版本。",
    }


def _family(label_record: dict[str, Any], lines: list[dict[str, Any]]) -> str | None:
    catalog = label_record.get("catalog")
    if catalog in {"so101", "openarm"}:
        return catalog
    part_id = label_record.get("part_id")
    if part_id in SO101_SKUS:
        return "so101"
    if part_id in OPENARM_SKUS:
        return "openarm"
    for line in lines:
        sku = line.get("quoted_sku")
        if sku in SO101_SKUS:
            return "so101"
        if sku in OPENARM_SKUS or line.get("joint") in JOINT_SKU:
            return "openarm"
        raw = (line.get("quoted_sku_raw") or "").upper().replace(" ", "")
        if raw.startswith("ST-3215") or raw.startswith("STS3215") or "C044" in raw or "C046" in raw:
            return "so101"
        if "J4340" in raw:
            return "openarm"
    return None


def _quoted_raw(findings: list[dict[str, Any]], lines: list[dict[str, Any]]) -> str | None:
    raw = next(
        (
            row.get("quoted_sku_raw") or row.get("quoted_sku")
            for row in findings
            if row["code"] in {"unknown_quoted_sku", "sku_mismatch", "alias_conflict"}
        ),
        None,
    )
    if raw:
        return str(raw)
    return next((line.get("quoted_sku_raw") or line.get("quoted_sku") for line in lines if line.get("quoted_sku_raw") or line.get("quoted_sku")), None)


def _named_openarm_bits(lines: list[dict[str, Any]]) -> tuple[list[str], list[str]]:
    en_bits: list[str] = []
    zh_bits: list[str] = []
    for line in lines:
        sku = line.get("quoted_sku")
        joint = line.get("joint")
        if sku in OPENARM_SKUS and joint in JOINT_SKU:
            en_bits.append(f"{joint} as {sku}")
            zh_bits.append(f"{joint} 为 {sku}")
        elif sku in OPENARM_SKUS:
            en_bits.append(sku)
            zh_bits.append(sku)
    return en_bits, zh_bits


def _c046_note() -> dict[str, str]:
    return {
        "en": "One public C046 sheet prints 1:191 on the cover and 1/147 in the gear-ratio row.",
        "zh": "一份公开的 C046 规格书封面写 1:191，减速比栏写 1/147。",
    }


def _question_for(decision: str, findings: list[dict[str, Any]], lines: list[dict[str, Any]], label_record: dict[str, Any]) -> dict[str, str]:
    codes = {row["code"] for row in findings}
    family = _family(label_record, lines)
    if "duplicate_joint" in codes:
        joint = next(row.get("joint") for row in findings if row["code"] == "duplicate_joint")
        expected = JOINT_SKU.get(joint, "the public SKU")
        return {
            "en": f"Two quote lines name {joint} with different values. Please keep one line for {joint} as {expected} and confirm the revision printed on that motor.",
            "zh": f"两条报价行都写了 {joint}，但内容不同。请只保留一行 {joint}，型号为 {expected}，并确认该电机铭牌上的版本。",
        }
    if "reversal" in codes or "missing_p" in codes or "extra_p" in codes:
        extra_en = ""
        extra_zh = ""
        if "alias_conflict" in codes:
            extra_en = " The part label and the quoted SKU also name different public motors."
            extra_zh = "型号标签与报价型号还对应不同的公开电机。"
        return {
            "en": "Please quote DM-J4340P-2EC for J3 and DM-J4340-2EC for J4 on separate lines, and confirm which revision is printed on each motor." + extra_en,
            "zh": "请按 J3 所需的 DM-J4340P-2EC 和 J4 所需的 DM-J4340-2EC 分行重新报价，并确认每台电机铭牌上的版本。" + extra_zh,
        }
    if "buried_top_level" in codes:
        return {
            "en": "Please send one quote list with every SKU, joint, revision and ratio on the lines, and keep those values the same as any top-level fields.",
            "zh": "请把每个型号、关节、版本和减速比都写在报价行里，并与顶层字段保持一致。",
        }
    if "missing_quoted_sku" in codes:
        if family == "so101":
            return {
                "en": "Please write the public SO101 SKU on each quoted line, either ST-3215-C044 or ST-3215-C046.",
                "zh": "请在每条报价行写明公开的 SO101 型号，即 ST-3215-C044 或 ST-3215-C046。",
            }
        return {
            "en": "Please write the public motor SKU on each quoted line. For OpenArm 2.0, J3 is DM-J4340P-2EC and J4 is DM-J4340-2EC.",
            "zh": "请在每条报价行写明公开电机型号。OpenArm 2.0 的 J3 为 DM-J4340P-2EC，J4 为 DM-J4340-2EC。",
        }
    if "unknown_joint" in codes or "missing_target" in codes or "target_contradicts_label" in codes:
        return {
            "en": "Please write J3 or J4 on each OpenArm quote line, matching the part label. J3 is DM-J4340P-2EC and J4 is DM-J4340-2EC.",
            "zh": "请在每条 OpenArm 报价行写明 J3 或 J4，并与型号标签一致。J3 为 DM-J4340P-2EC，J4 为 DM-J4340-2EC。",
        }
    if "unknown_quoted_sku" in codes or "sku_mismatch" in codes or "alias_conflict" in codes or "mixed_known_unknown" in codes:
        finding = next((row for row in findings if row["code"] in {"unknown_quoted_sku", "sku_mismatch", "alias_conflict"}), None)
        shown = (finding or {}).get("quoted_sku_raw") or (finding or {}).get("quoted_sku") or _quoted_raw(findings, lines) or "the quoted code"
        joint = (finding or {}).get("joint")
        if joint not in JOINT_SKU:
            joint = next((line.get("joint") for line in lines if (line.get("quoted_sku_raw") == shown or line.get("quoted_sku") == shown) and line.get("joint") in JOINT_SKU), None)
        expected = JOINT_SKU.get(joint) if joint else None
        label_part = label_record.get("part_id") if label_record.get("part_id") in PUBLIC_SKUS else None
        if family == "so101" or (label_part in SO101_SKUS):
            wanted_en = label_part or "ST-3215-C044 and ST-3215-C046"
            wanted_zh = label_part or "ST-3215-C044 和 ST-3215-C046"
            note = _c046_note()
            return {
                "en": f"The quote lists {shown}. Please quote {wanted_en} for the SO101 leader and confirm the gear ratio printed on the units. {note['en']}",
                "zh": f"报价写的是 {shown}。请按 SO101 所需的 {wanted_zh} 重新报价，并确认实物上的减速比。{note['zh']}",
            }
        if expected and joint:
            return {
                "en": f"The quote lists {shown} for {joint}. Please quote {expected} for {joint} and confirm which revision is printed on it.",
                "zh": f"报价把 {joint} 写成 {shown}。请按 {joint} 所需的 {expected} 重新报价，并确认电机铭牌上的版本。",
            }
        if label_part in OPENARM_SKUS:
            joint_for_label = SKU_JOINT[label_part]
            return {
                "en": f"The quote lists {shown}. Please quote {label_part} for {joint_for_label} and confirm which revision is printed on it.",
                "zh": f"报价写的是 {shown}。请按 {joint_for_label} 所需的 {label_part} 重新报价，并确认电机铭牌上的版本。",
            }
        return {
            "en": f"The quote lists {shown}. Please quote DM-J4340P-2EC for J3 and DM-J4340-2EC for J4, and confirm which revision is printed on each motor.",
            "zh": f"报价写的是 {shown}。请按 J3 所需的 DM-J4340P-2EC 和 J4 所需的 DM-J4340-2EC 重新报价，并确认每台电机铭牌上的版本。",
        }
    if "c046_sheet_contradiction" in codes or (label_record.get("part_id") == "ST-3215-C046") or label_record.get("catalog") == "so101":
        q = dict(records.catalog_record("so101").get("question") or {})
        extra_en = []
        extra_zh = []
        if "ratio_mismatch" in codes:
            extra_en.append("The current quote does not match the project 1/147 claim.")
            extra_zh.append("当前报价与项目要求的 1/147 不一致。")
        if "c046_revision_unlisted" in codes:
            extra_en.append("The quote also names a revision that the public C046 records do not list.")
            extra_zh.append("报价还写了公开 C046 记录未列出的版本。")
        if extra_en:
            q = {
                "en": (q.get("en", "") + " " + " ".join(extra_en)).strip(),
                "zh": (q.get("zh", "") + "".join(extra_zh)).strip(),
            }
        return q
    if "unrecognized_revision" in codes:
        raw = next((row.get("quoted_revision") for row in findings if row["code"] == "unrecognized_revision"), "the quoted revision")
        sku = next((line.get("quoted_sku") for line in lines if line.get("quoted_sku") in OPENARM_SKUS), None)
        joint = next((line.get("joint") for line in lines if line.get("joint") in JOINT_SKU), None)
        target_en = f"{sku} for {joint}" if sku and joint else (sku or "the quoted OpenArm motor")
        target_zh = f"{joint} 的 {sku}" if sku and joint else (sku or "已报价的 OpenArm 电机")
        return {
            "en": f"The quote names revision {raw} on {target_en}. Please confirm whether V1.0 or V1.1 is printed on that motor.",
            "zh": f"报价在 {target_zh} 上写了版本 {raw}。请确认该电机铭牌上印的是 V1.0 还是 V1.1。",
        }
    if any((line.get("quoted_sku") or "") in OPENARM_SKUS for line in lines) or label_record.get("catalog") == "openarm":
        named = [line.get("revision") for line in lines if line.get("revision")]
        if decision == "confirm_named_revision" and named:
            rev = named[0]
            en_bits, zh_bits = _named_openarm_bits(lines)
            named_en = " and ".join(en_bits) if en_bits else "the quoted OpenArm motors"
            named_zh = "、".join(zh_bits) if zh_bits else "已报价的 OpenArm 电机"
            return {
                "en": f"The quote names {named_en} at {rev}. Please confirm that {rev} is printed on each of those motors.",
                "zh": f"报价写明 {named_zh}，版本为 {rev}。请确认这些电机铭牌上印有 {rev}。",
            }
        return dict(records.catalog_record("openarm").get("question") or {})
    question = label_record.get("question")
    if isinstance(question, dict):
        return dict(question)
    return {
        "en": "Please confirm the public part code, ratio and revision printed on the units you would ship.",
        "zh": "请确认拟发货实物上印刷的公开型号、减速比和版本。",
    }


def _quote_mode(payload: dict[str, Any], lines_in: list[dict[str, Any]]) -> bool:
    if payload.get("lines") is not None:
        return True
    return any(payload.get(key) not in (None, "") for key in ("quoted_sku", "sku", "joint", "target_joint", "revision", "ratio"))


def check_quoted_part(payload: dict[str, Any] | None) -> dict[str, Any]:
    verify_pinned_records()
    if not isinstance(payload, dict):
        return _refuse("Send a JSON object with a public label.", "请发送带公开型号的 JSON 对象。")
    if _blocked(payload):
        return _refuse(
            "This checker accepts a public part label and quoted SKU, joint, revision and ratio only.",
            "本核对只接受公开型号以及报价中的型号、关节、版本和减速比。",
        )
    extra = sorted(key for key in payload if key not in ALLOWED_TOP)
    if extra:
        return _refuse(
            "This checker accepts a public part label and quoted SKU, joint, revision and ratio only.",
            "本核对只接受公开型号以及报价中的型号、关节、版本和减速比。",
        )

    label = _text(payload.get("label") or payload.get("part_id"))
    raw_lines = payload.get("lines")
    lines_in: list[dict[str, Any]] = []
    if raw_lines is not None:
        if not isinstance(raw_lines, list) or not raw_lines or len(raw_lines) > MAX_LINES:
            return _refuse("Send one to eight quoted lines.", "请提供一至八条报价行。")
        for item in raw_lines:
            if not isinstance(item, dict) or _blocked(item):
                return _refuse("Each quoted line must be a public object.", "每条报价行必须是公开字段对象。")
            extra_line = sorted(key for key in item if key not in LINE_FIELDS)
            if extra_line:
                return _refuse("Each quoted line must be a public object.", "每条报价行必须是公开字段对象。")
            lines_in.append(item)
    else:
        lines_in.append(
            {
                "label": label,
                "quoted_sku": payload.get("quoted_sku") or payload.get("sku"),
                "joint": payload.get("joint") or payload.get("target_joint"),
                "revision": payload.get("revision"),
                "ratio": payload.get("ratio"),
            }
        )

    if not label and not any(_text(item.get("quoted_sku") or item.get("sku") or item.get("label") or item.get("joint")) for item in lines_in):
        return _refuse("Send a public part label.", "请提供公开型号。")

    label_record: dict[str, Any] = {}
    if label:
        resolved = records.resolve_id(label)
        if resolved in {"so101", "openarm"}:
            label_record = records.catalog_record(resolved)
        elif resolved:
            label_record = records.part_record(resolved)
        else:
            return records.unknown_part() | {
                "offline": True,
                "decision": "unknown_part",
                "comparison": "incomplete",
                "lot_confirmation": "not_applicable",
                "next_action": {
                    "en": "Send a public SO101 or OpenArm 2.0 label.",
                    "zh": "请提供公开的 SO101 或 OpenArm 2.0 型号。",
                },
            }

    quote_mode = _quote_mode(payload, lines_in)
    label_part = _label_part_id(label_record, label)
    lines = [_normalize_line(item, label) for item in lines_in] if quote_mode else []
    findings: list[dict[str, Any]] = []
    if quote_mode:
        for line in lines:
            findings.extend(_line_findings(line, label_part, True))
        findings.extend(_set_findings(lines))
        findings.extend(_buried_findings(payload, lines))

    deduped: list[dict[str, Any]] = []
    seen_codes: set[tuple[Any, ...]] = set()
    for row in findings:
        key = (row.get("code"), row.get("quoted_sku"), row.get("quoted_sku_raw"), row.get("joint"), row.get("quoted_ratio"), row.get("quoted_revision"))
        if key in seen_codes:
            continue
        seen_codes.add(key)
        deduped.append(row)
    findings = deduped

    if not label_record and lines:
        first_sku = next((line.get("quoted_sku") for line in lines if line.get("quoted_sku")), None)
        if first_sku:
            label_record = records.part_record(first_sku)

    if not quote_mode and label_record.get("ok"):
        part_ids = []
        if label_record.get("part_id"):
            part_ids = [label_record["part_id"]]
        elif label_record.get("parts"):
            part_ids = [row.get("part_id") for row in label_record["parts"] if row.get("part_id")]
        if "ST-3215-C046" in part_ids or label_record.get("part_id") == "ST-3215-C046" or label_record.get("catalog") == "so101":
            if not any(row.get("code") == "c046_sheet_contradiction" for row in findings):
                findings.append(_c046_contradiction())
        decision = str(label_record.get("decision") or "ask_supplier")
        values = [_public_values(part_id) for part_id in part_ids]
        catalog_id = label_record.get("catalog") if label_record.get("catalog") in {"so101", "openarm"} and not label_record.get("part_id") else None
        return _base_result(
            decision=decision,
            comparison="lookup",
            lot_confirmation="not_applicable",
            next_action=_next_action(decision, findings, lines),
            question=_question_for(decision, findings, lines, label_record),
            findings=findings,
            values=values,
            sources=_collect_sources(part_ids, catalog_id),
            label=label,
            quoted_lines=[],
        )

    decision = _decision_for(findings, lines, label_record, quote_mode)
    part_ids: list[str] = []
    for line in lines:
        sku = line.get("quoted_sku")
        if sku and sku not in part_ids:
            part_ids.append(sku)
    if label_part and label_part not in part_ids:
        part_ids.append(label_part)
    expected = []
    for line in lines:
        joint = line.get("joint")
        if joint in JOINT_SKU:
            expected.append({"joint": joint, "sku": JOINT_SKU[joint]})
    values = []
    for part_id in part_ids:
        row = _public_values(part_id)
        match = next((line for line in lines if line.get("quoted_sku") == part_id), None)
        if match and part_id in OPENARM_SKUS:
            row["quoted_revision"] = match.get("revision") or match.get("unrecognized_revision")
            row["quoted_joint"] = match.get("joint")
            row["torque_for_quoted_revision"] = _torque_for_revision(records.part_record(part_id), match.get("revision"))
        values.append(row)
    catalog_id = None
    if label_record.get("catalog") in {"so101", "openarm"} and not label_record.get("part_id"):
        catalog_id = label_record.get("catalog")
    public_lines = []
    for line in lines:
        public_lines.append({
            "quoted_sku_raw": line.get("quoted_sku_raw"),
            "quoted_sku": line.get("quoted_sku"),
            "joint": line.get("joint"),
            "unknown_joint": line.get("unknown_joint"),
            "revision": line.get("revision"),
            "revision_raw": line.get("revision_raw"),
            "unrecognized_revision": line.get("unrecognized_revision"),
            "ratio": line.get("ratio"),
            "label": line.get("label"),
        })
    return _base_result(
        decision=decision,
        comparison=_comparison(decision, quote_mode, findings),
        lot_confirmation=_lot_confirmation(decision, quote_mode),
        next_action=_next_action(decision, findings, lines),
        question=_question_for(decision, findings, lines, label_record),
        findings=findings,
        values=values,
        sources=_collect_sources(part_ids, catalog_id),
        label=label,
        quoted_lines=public_lines,
        expected=expected,
    )


def render_text(result: dict[str, Any]) -> str:
    return json.dumps(result, ensure_ascii=False, indent=2)


def main() -> int:
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else None
    except json.JSONDecodeError:
        payload = None
    if payload is not None and not isinstance(payload, dict):
        payload = None
    result = check_quoted_part(payload)
    sys.stdout.write(render_text(result) + "\n")
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
