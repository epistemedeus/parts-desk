#!/usr/bin/env python3
"""Offline hardware packet compiler.

Import:
  import hardware_compiler as hc
  hc.handle("compile", payload)

CLI:
  python3 hardware_compiler.py compile --input packet.json
  python3 hardware_compiler.py sample --example openarm_j3_j4
"""

from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from copy import deepcopy
from typing import Any

SCHEMA = "pilot-hardware-compiler.v2"
KGF_CM_TO_N_M = 9.80665 * 0.01
G_TO_KG = 0.001
LOW_CONFIDENCE = 0.6

SOURCES = {
    "so101_readme": {
        "issuer": "TheRobotStudio/SO-ARM100",
        "kind": "project-readme",
        "url": "https://github.com/TheRobotStudio/SO-ARM100/blob/141aea7bcac2744d92998e30268c413202a56f96/README.md",
        "sha256": "ee75dc2645fa1f509c41fc7d58c11a8098c4d5b497a86acdfe04bb2d56c519ef",
        "lines": "L81-L83",
    },
    "issue_161": {
        "issuer": "TheRobotStudio/SO-ARM100 issue 161",
        "kind": "github-issue",
        "url": "https://github.com/TheRobotStudio/SO-ARM100/issues/161",
        "note": "C044/C046 treated as manufacturer MODEL fields on public sheets.",
    },
    "c044_akizuki": {
        "issuer": "Akizuki Denshi hosted FEETECH sheet",
        "kind": "distributor-datasheet",
        "url": "https://akizukidenshi.com/goodsaffix/ST-3215-C044%20SEPC.pdf",
        "sha256": "10a23c3c12221d0cfd7d4d031cf93750d6ad86f129c91cb549bfbc89dd6464df",
        "bytes": 583975,
        "pages": 13,
    },
    "c044_seeed": {
        "issuer": "Seeed Studio hosted FEETECH sheet",
        "kind": "distributor-datasheet",
        "url": "https://files.seeedstudio.com/products/Feetech/101090141_Feetech_ST-3215-C044_Datasheet.pdf",
        "sha256": "6e3a92b7dd77fe5fcd734c4db0f12d341130aa6f84c2eaad67833c18cafb4d4e",
        "bytes": 595495,
        "pages": 8,
    },
    "c046_akizuki": {
        "issuer": "Akizuki Denshi hosted FEETECH sheet",
        "kind": "distributor-datasheet",
        "url": "https://akizukidenshi.com/goodsaffix/ST-3215-C046%20SEPC.pdf",
        "sha256": "0ae6bb53f7f361aaf363145daacc5b44536a31137c2d5aede3dc45f62aa99c2c",
        "bytes": 1502419,
        "pages": 14,
    },
    "c046_seeed": {
        "issuer": "Seeed Studio hosted FEETECH sheet",
        "kind": "distributor-datasheet",
        "url": "https://files.seeedstudio.com/products/Feetech/101090142_Feetech_ST-3215-C046_Datasheet.pdf",
        "sha256": "f6a82984f80d8017b9500c6e5827ba7d18682492211260b9da048d7a37e8769c",
        "bytes": 608248,
        "pages": 8,
    },
    "openarm_bom_xlsx": {
        "issuer": "OpenArm published BOM spreadsheet",
        "kind": "project-bom",
        "url": "https://docs.google.com/spreadsheets/d/15p1PYmEKcDmnYQ5Hy_trM8gIoFCADF5a/export?format=xlsx",
        "spreadsheet_id": "15p1PYmEKcDmnYQ5Hy_trM8gIoFCADF5a",
        "sha256": "659669842718ba24f44fa7d1436c7ad56ef45f102118ad53bccc5f3652e78726",
        "bytes": 15731,
        "sheet": "BOM",
    },
    "openarm_motor_en": {
        "issuer": "OpenArm docs",
        "kind": "project-docs",
        "url": "https://docs.openarm.dev/hardware/openarm-2.0/motor/",
        "sha256": "574417c46f91524150194f7f974a022adf5a41a40665a8512873284f5facddf1",
        "updated": "2026-12-23",
    },
    "openarm_motor_ja": {
        "issuer": "OpenArm docs JA",
        "kind": "project-docs",
        "url": "https://docs.openarm.dev/ja/hardware/openarm-2.0/motor/",
        "sha256": "b55ad91ab9355a236c8a64cdf3b8746c228d7c8afcf44f99eb1916c3f112d4a6",
    },
    "j4340p_en": {
        "issuer": "DAMIAO / Enactic English manual",
        "kind": "manufacturer-manual-en",
        "url": "https://damiao.enactic.ai/en/products/hardware/dm-j4340p-2ec-v1.0",
        "sha256": "f24acb18065d725c478cb873cd26f4e92de8dbad01ce2c028345b66c28e33bd3",
        "doc_version": "V1.0",
        "doc_date": "2023.11.16",
    },
    "j4340p_ja": {
        "issuer": "DAMIAO / Enactic Japanese manual",
        "kind": "manufacturer-manual-ja",
        "url": "https://damiao.enactic.ai/products/hardware/dm-j4340p-2ec-v1.0",
        "sha256": "1050c560f5a754b9df9ec04fb6cb777c134a51abdad2a435e97c1dae40e353ca",
    },
    "j4340_en": {
        "issuer": "DAMIAO / Enactic English manual",
        "kind": "manufacturer-manual-en",
        "url": "https://damiao.enactic.ai/en/products/hardware/dm-j4340-2ec-v1.0",
        "sha256": "326e308cbc55283d8a8dee81de8917c6a27db94900f5c98eb2c089526fc62b9b",
        "doc_version": "V1.0",
        "doc_date": "2024.03.14",
    },
    "j4340_ja": {
        "issuer": "DAMIAO / Enactic Japanese manual",
        "kind": "manufacturer-manual-ja",
        "url": "https://damiao.enactic.ai/products/hardware/dm-j4340-2ec-v1.0",
        "sha256": "2ad3ed27170e52948ee446f3cd365c12fc7549315442077ead24bc1f97d22bf1",
    },
    "damiao_cn_j4340p": {
        "issuer": "深圳市达妙科技有限公司",
        "kind": "manufacturer-page",
        "url": "https://www.damiaokeji.com/index.php?c=show&id=101",
        "sha256": "0579df038ebbdaab99fb7d957f9c8270797ff9b897b55cc9d9d4cce7115eef22",
        "modelLabel": "DM-J4340P-2EC",
        "written": "额定扭矩：9Nm 峰值扭矩：27Nm",
    },
    "damiao_cn_j4340": {
        "issuer": "深圳市达妙科技有限公司",
        "kind": "manufacturer-page",
        "url": "https://www.damiaokeji.com/index.php?c=show&id=100",
        "sha256": "28d279438b7eba1a9866d647b34222afe6fac28e7f63f62a3b0a337e28d12a56",
        "modelLabel": "DM-J4340-2EC",
        "written": "额定扭矩：9Nm 峰值扭矩：27Nm",
    },
    "damiao_cn_j4340p_v11": {
        "issuer": "深圳市达妙科技有限公司",
        "kind": "manufacturer-page",
        "url": "https://www.damiaokeji.com/index.php?c=show&id=134",
        "sha256": "2e64aeed7d0f15f043ce8481e43a958212913deae549a8191ccb06925b6f40d4",
        "modelLabel": "DM-J4340P-2EC V1.1",
        "written": "额定扭矩：12Nm 峰值扭矩：40Nm",
    },
    "damiao_cn_j4340_v11": {
        "issuer": "深圳市达妙科技有限公司",
        "kind": "manufacturer-page",
        "url": "https://www.damiaokeji.com/index.php?c=show&id=135",
        "sha256": "14cb369b8869e442f450c4453ace37e819b3a0f5557bf937b5756662db8258d5",
        "modelLabel": "DM-J4340-2EC V1.1",
        "written": "额定扭矩：12Nm 峰值扭矩：40Nm",
    },
}

# Alias only when the packet records the short MODEL or family name.
ALIASES = {
    "C044": {"sku": "ST-3215-C044", "evidence": "issue_161"},
    "C046": {"sku": "ST-3215-C046", "evidence": "issue_161"},
    "STS3215-C044": {"sku": "ST-3215-C044", "evidence": "c044_seeed"},
    "STS3215-C046": {"sku": "ST-3215-C046", "evidence": "c046_seeed"},
    "ST-3215-C044": {"sku": "ST-3215-C044", "evidence": None},
    "ST-3215-C046": {"sku": "ST-3215-C046", "evidence": None},
    "DM-J4340P-2EC": {"sku": "DM-J4340P-2EC", "evidence": None},
    "DM-J4340-2EC": {"sku": "DM-J4340-2EC", "evidence": None},
}

CATALOG = {
    "ST-3215-C044": {
        "family": "FEETECH STS3215",
        "voltage_v": 7.4,
        "voltage_range_v": [5.0, 8.4],
        "ratio": "1/191",
        "mass_g": 55.0,
        "mass_tol_g": 1.0,
        "mass_source": "c044_akizuki",
        "mass_page": 7,
        "ratio_sources": [
            {"source": "c044_akizuki", "cover": "1/191", "table": "1/191", "cover_page": 1, "table_page": 7},
            {"source": "c044_seeed", "cover": "1/191", "table": "1/191", "cover_page": 1, "table_page": 4},
        ],
        "torque_conflict": True,
        "torque_readings": [
            {
                "source": "c044_akizuki",
                "page": 5,
                "stall_kgf_cm": {"6V": 12.5, "7.4V": 16.0},
                "rated_kgf_cm": {"6V": 4.1, "7.4V": 5.2},
                "stall_condition": "Stall Torque (at locked)",
                "rated_condition": "Rated Torgue",
            },
            {
                "source": "c044_seeed",
                "page": 3,
                "stall_kgf_cm": {"6V": 24.3, "7.4V": 27.4},
                "rated_kgf_cm": {"6V": 8.0, "7.4V": 9.0},
                "stall_condition": "Stall Torque (at locked)",
                "rated_condition": "Rated Torgue",
            },
        ],
        "cable_conflict": [
            {"source": "c044_seeed", "page": 4, "cable_cm": 15},
            {"source": "c044_akizuki", "page": 7, "cable_cm": 20},
        ],
    },
    "ST-3215-C046": {
        "family": "FEETECH STS3215",
        "voltage_v": 7.4,
        "voltage_range_v": [5.0, 8.4],
        "ratio": None,
        "ratio_status": "conflict",
        "mass_g": 55.0,
        "mass_tol_g": 1.0,
        "mass_source": "c046_seeed",
        "mass_page": 4,
        "ratio_sources": [
            {"source": "c046_akizuki", "cover": "1/191", "table": "1/147", "cover_page": 1, "table_page": 7},
            {"source": "c046_seeed", "cover": "1/147", "table": "1/147", "cover_page": 1, "table_page": 4},
        ],
        "torque_conflict": False,
        "torque_readings": [
            {
                "source": "c046_seeed",
                "page": 3,
                "stall_kgf_cm": {"6V": 9.2, "7.4V": 14.4},
                "rated_kgf_cm": {"6V": 3.1, "7.4V": 4.8},
                "stall_condition": "Stall Torque (at locked)",
                "rated_condition": "Rated Torgue",
            },
            {
                "source": "c046_akizuki",
                "page": 5,
                "stall_kgf_cm": {"6V": 9.2, "7.4V": 14.4},
                "rated_kgf_cm": {"6V": 3.1, "7.4V": 4.8},
                "stall_condition": "Stall Torque (at locked)",
                "rated_condition": "Rated Torgue",
            },
        ],
    },
    "DM-J4340P-2EC": {
        "family": "DAMIAO 4340",
        "voltage_v": 24.0,
        "ratio": "40:1",
        "mass_g": 375.0,
        "mass_note": "Approx / 約",
        "rated_n_m": 9.0,
        "peak_n_m": 27.0,
        "torque_type": "rated/peak as labeled",
        "torque_condition": "unknown",
        "height_mm": 56.5,
        "manual_sources": ["j4340p_en", "j4340p_ja"],
        "cn_base": "damiao_cn_j4340p",
        "cn_v11": "damiao_cn_j4340p_v11",
        "v11_rated_n_m": 12.0,
        "v11_peak_n_m": 40.0,
    },
    "DM-J4340-2EC": {
        "family": "DAMIAO 4340",
        "voltage_v": 24.0,
        "ratio": "40:1",
        "mass_g": 362.0,
        "mass_note": "approx / 約",
        "rated_n_m": 9.0,
        "peak_n_m": 27.0,
        "torque_type": "rated/peak as labeled",
        "torque_condition": "unknown",
        "height_mm": 53.3,
        "manual_sources": ["j4340_en", "j4340_ja"],
        "cn_base": "damiao_cn_j4340",
        "cn_v11": "damiao_cn_j4340_v11",
        "v11_rated_n_m": 12.0,
        "v11_peak_n_m": 40.0,
    },
}

EXAMPLES = {
    "so101_leader": {
        "buyer": "SO-101 leader buyer",
        "need": "Two C044 and three C046 for the leader, exact suffix, voltage and ratio.",
        "lines": [
            {"sku": "ST-3215-C044", "qty": 2, "role": "leader L1 L3", "voltage_v": 7.4, "ratio": "1/191"},
            {"sku": "ST-3215-C046", "qty": 3, "role": "leader L4-L6", "voltage_v": 7.4, "ratio": "1/147"},
        ],
        "project_claim": {
            "source": "so101_readme",
            "C044": {"qty": 2, "voltage_v": 7.4, "ratio": "1/191"},
            "C046": {"qty": 3, "voltage_v": 7.4, "ratio": "1/147"},
        },
    },
    "openarm_j3_j4": {
        "buyer": "OpenArm 2.0 actuator buyer",
        "need": "Keep J3 DM-J4340P-2EC qty 2 separate from J4 DM-J4340-2EC qty 2, revision unknown.",
        "lines": [
            {"sku": "DM-J4340P-2EC", "qty": 2, "joint": "J3", "revision": None},
            {"sku": "DM-J4340-2EC", "qty": 2, "joint": "J4", "revision": None},
        ],
        "project_claim": {
            "source": "openarm_bom_xlsx",
            "J3": {"sku": "DM-J4340P-2EC", "qty": 2, "revision": None},
            "J4": {"sku": "DM-J4340-2EC", "qty": 2, "revision": None},
        },
    },
}

FICTIONAL_URDF = """<?xml version="1.0"?>
<!-- FICTIONAL parser fixture. Not a real motor, arm, or measured part. -->
<robot name="fictional_parser_fixture">
  <link name="base">
    <inertial>
      <origin xyz="0 0 0" rpy="0 0 0"/>
      <mass value="1.0"/>
      <inertia ixx="0.01" ixy="0" ixz="0" iyy="0.01" iyz="0" izz="0.01"/>
    </inertial>
  </link>
  <link name="tip">
    <inertial>
      <origin xyz="0 0 0" rpy="0 0 0"/>
      <mass value="0.1"/>
      <inertia ixx="0.001" ixy="0" ixz="0" iyy="0.001" iyz="0" izz="0.001"/>
    </inertial>
  </link>
  <joint name="hinge" type="revolute">
    <parent link="base"/>
    <child link="tip"/>
    <origin xyz="0 0 0.1" rpy="0 0 0"/>
    <axis xyz="0 0 1"/>
    <limit lower="-1.57" upper="1.57" effort="1.0" velocity="1.0"/>
  </joint>
</robot>
"""

FICTIONAL_MJCF = """<?xml version="1.0"?>
<!-- FICTIONAL parser fixture. Not a real motor, arm, or measured part. -->
<mujoco model="fictional_parser_fixture">
  <compiler angle="radian"/>
  <worldbody>
    <body name="base" pos="0 0 0">
      <inertial pos="0 0 0" mass="1.0" diaginertia="0.01 0.01 0.01"/>
      <joint name="hinge" type="hinge" axis="0 0 1" range="-1.57 1.57"/>
      <geom type="box" size="0.05 0.05 0.05"/>
    </body>
  </worldbody>
</mujoco>
"""

SIM_REQUIRED = (
    "link_names",
    "link_mass_kg",
    "inertia_tensor",
    "joint_names",
    "joint_types",
    "joint_parent_child",
    "joint_origins",
    "joint_axes",
    "joint_limits",
    "link_geometry",
)


def _nm_from_kgf_cm(value: float) -> float:
    return round(value * KGF_CM_TO_N_M, 6)


def _kg_from_g(value: float) -> float:
    return round(value * G_TO_KG, 6)


def _unknown(field: str, reason: str) -> dict[str, Any]:
    return {"field": field, "status": "unknown", "reason": reason}


def _refuse(reason: str, recovery: str, **extra: Any) -> dict[str, Any]:
    out = {"ok": False, "status": "refused", "reason": reason, "recovery": recovery}
    out.update(extra)
    return out


def _source_record(source_id: str) -> dict[str, Any]:
    rec = dict(SOURCES[source_id])
    rec["id"] = source_id
    return rec


def _ratio_key(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip().replace(":", "/").replace(" ", "")
    return text or None


def _normalize_sku(raw: str) -> tuple[str, str, dict[str, Any] | None]:
    original = (raw or "").strip()
    text = original.upper().replace("STS3215", "ST-3215")
    alias = ALIASES.get(text)
    if alias:
        note = None
        if alias["evidence"] and text != alias["sku"]:
            note = {
                "original": original,
                "canonical": alias["sku"],
                "evidence": alias["evidence"],
                "citation": _source_record(alias["evidence"]),
            }
        return alias["sku"], original, note
    return text or original, original, None


def _revision_value(raw: Any) -> str | None:
    if raw in (None, "", "unmarked", "unknown"):
        return None
    return str(raw).strip()


def _confidence(line: dict[str, Any]) -> float | None:
    raw = line.get("confidence")
    if raw is None:
        return None
    if isinstance(raw, str) and raw.strip().lower() in {"low", "unknown"}:
        return 0.0
    try:
        return float(raw)
    except (TypeError, ValueError):
        return 0.0


def _check_units(payload: dict[str, Any]) -> dict[str, Any] | None:
    units = payload.get("units") or {}
    allowed = {
        "voltage": {"V", "v", None},
        "mass": {"g", "kg", None},
        "torque": {"N.m", "N·m", "Nm", "kgf.cm", "kg.cm", None},
        "ratio": {"ratio", None},
    }
    for key, allowed_set in allowed.items():
        got = units.get(key)
        if got not in allowed_set:
            return _refuse(
                f"Wrong unit for {key}: {got!r}.",
                "Resubmit with V, g or kg, N.m or kg.cm, and a ratio string.",
            )
    return None


def _si_mass(grams: float, source: str, page: int | None = None, note: str | None = None) -> dict[str, Any]:
    original: dict[str, Any] = {"value": grams, "unit": "g"}
    if note:
        original["note"] = note
    out = {"value_kg": _kg_from_g(grams), "original": original, "source": source}
    if page is not None:
        out["pdf_page"] = page
    return out


def _line_key(line: dict[str, Any]) -> tuple[Any, ...]:
    sku, _, _ = _normalize_sku(str(line.get("sku", "")))
    return (
        sku,
        line.get("joint") or line.get("role") or "",
        _revision_value(line.get("revision")),
        line.get("voltage_v"),
        _ratio_key(line.get("ratio")),
    )


def _merge_duplicates(lines: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    merged: list[dict[str, Any]] = []
    notes: list[dict[str, Any]] = []
    index: dict[tuple[Any, ...], int] = {}
    for i, raw in enumerate(lines):
        line = deepcopy(raw)
        key = _line_key(line)
        if key in index:
            dest = merged[index[key]]
            qty_a = dest.get("qty")
            qty_b = line.get("qty")
            if isinstance(qty_a, int) and isinstance(qty_b, int):
                dest["qty"] = qty_a + qty_b
            notes.append(
                {
                    "sku": key[0],
                    "joint": key[1] or None,
                    "source_indexes": [index[key], i],
                    "quantities": [qty_a, qty_b],
                    "merged_qty": dest.get("qty"),
                }
            )
            dest.setdefault("duplicate_sources", []).append(i)
            continue
        index[key] = len(merged)
        line["_source_index"] = i
        merged.append(line)
    return merged, notes


def _catalog_for(sku: str, evidence_rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    if sku in CATALOG:
        return deepcopy(CATALOG[sku])
    for row in evidence_rows:
        if not row.get("trusted"):
            continue
        if _normalize_sku(str(row.get("sku", "")))[0] != sku:
            continue
        fields = row.get("fields") or {}
        if not fields:
            continue
        cat = {
            "family": fields.get("family") or sku,
            "voltage_v": fields.get("voltage_v"),
            "ratio": fields.get("ratio"),
            "mass_g": fields.get("mass_g"),
            "from_evidence": True,
            "evidence_citation": row.get("citation"),
            "evidence_issuer": row.get("issuer"),
        }
        return cat
    return None


def _apply_field_evidence(packet: dict[str, Any], sku: str, evidence_rows: list[dict[str, Any]]) -> None:
    applied = []
    for row in evidence_rows:
        if _normalize_sku(str(row.get("sku", "")))[0] != sku:
            continue
        record = {
            "trusted": bool(row.get("trusted")),
            "field": row.get("field"),
            "value": row.get("value"),
            "issuer": row.get("issuer"),
            "citation": row.get("citation"),
            "certification": False,
        }
        if not row.get("trusted"):
            packet.setdefault("evidence_ignored", []).append(record)
            continue
        field = row.get("field")
        value = row.get("value")
        if field == "ratio" and value:
            packet.setdefault("ratio", {})
            packet["ratio"]["value"] = value
            packet["ratio"]["status"] = "evidence_supplied"
            packet["ratio"]["evidence"] = record
            packet["gates"] = [g for g in packet.get("gates") or [] if g.get("field") != "ratio"]
            packet["conflicts"] = [c for c in packet.get("conflicts") or [] if c.get("field") != "ratio"]
            applied.append(record)
        elif field == "revision" and value:
            packet["revision"] = str(value)
            packet["gates"] = [g for g in packet.get("gates") or [] if g.get("field") != "revision"]
            applied.append(record)
        elif field == "torque" and isinstance(value, dict):
            packet.setdefault("torque", {})
            packet["torque"]["evidence"] = value
            packet["torque"]["status"] = "evidence_supplied"
            packet["gates"] = [g for g in packet.get("gates") or [] if g.get("field") != "torque"]
            applied.append(record)
        elif field == "voltage_v" and value is not None:
            packet["voltage"] = {"value_v": float(value), "unit": "V", "source": row.get("citation")}
            applied.append(record)
        else:
            packet.setdefault("evidence_unused", []).append(record)
    if applied:
        packet["evidence_applied"] = applied
        packet["certification"] = False


def _line_packet(line: dict[str, Any], evidence_rows: list[dict[str, Any]]) -> dict[str, Any]:
    sku, original_sku, alias_note = _normalize_sku(str(line.get("sku", "")))
    qty = line.get("qty")
    revision = _revision_value(line.get("revision"))
    cat = _catalog_for(sku, evidence_rows)
    packet: dict[str, Any] = {
        "sku": sku,
        "sku_original": original_sku,
        "qty": qty,
        "joint": line.get("joint") or line.get("role"),
        "revision": revision if revision else "unknown",
        "revision_rule": "Unmarked revision stays unknown. Sibling or catalogue pages do not fill it.",
    }
    if alias_note:
        packet["alias"] = alias_note
    conf = _confidence(line)
    if conf is not None:
        packet["confidence"] = conf
    gates: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = []
    if conf is not None and conf < LOW_CONFIDENCE:
        gates.append(_unknown("confidence", "Input confidence is below 0.6. Line stays off the solver handoff."))
        packet["low_confidence"] = True

    if cat is None:
        packet["status"] = "unknown_sku"
        gates.append(_unknown("sku", f"No catalog row or trusted evidence fields for {sku}."))
        packet["gates"] = gates
        packet["conflicts"] = conflicts
        return packet

    packet["model"] = sku
    if cat.get("voltage_v") is not None:
        packet["voltage"] = {
            "value_v": cat["voltage_v"],
            "unit": "V",
            "source": cat.get("mass_source")
            or (cat.get("manual_sources") or [None])[0]
            or cat.get("evidence_citation"),
        }
        if line.get("voltage_v") not in (None, cat["voltage_v"]):
            conflicts.append({"field": "voltage", "claimed": line.get("voltage_v"), "catalog_v": cat["voltage_v"]})

    if sku.startswith("ST-3215") or cat.get("ratio_sources"):
        packet["ratio"] = {
            "project_claim": line.get("ratio"),
            "status": cat.get("ratio_status", "agree" if cat.get("ratio") else "unknown"),
            "readings": cat.get("ratio_sources") or [],
        }
        if cat.get("ratio"):
            packet["ratio"]["value"] = cat["ratio"]
        else:
            packet["ratio"]["value"] = None
            if cat.get("ratio_status") == "conflict":
                conflicts.append(
                    {
                        "field": "ratio",
                        "sku": sku,
                        "detail": "C046 Akizuki cover prints 1:191; table and Seeed sheet print 1/147.",
                        "readings": cat.get("ratio_sources"),
                    }
                )
                gates.append(_unknown("ratio", "C046 ratio conflict is unresolved."))
        if line.get("ratio") and cat.get("ratio") and _ratio_key(line.get("ratio")) != _ratio_key(cat["ratio"]):
            conflicts.append({"field": "ratio", "claimed": line.get("ratio"), "catalog": cat["ratio"]})
        if cat.get("mass_g") is not None:
            packet["mass"] = _si_mass(cat["mass_g"], cat.get("mass_source") or "evidence", cat.get("mass_page"))
            if cat.get("mass_tol_g") is not None:
                packet["mass"]["tolerance_g"] = cat["mass_tol_g"]
        if cat.get("torque_readings"):
            packet["torque"] = {
                "status": "conflict" if cat.get("torque_conflict") else "sheet_agree",
                "unit_original": "kg.cm",
                "si_note": "Converted as kgf.cm using 9.80665 N per kgf.",
                "readings": [],
            }
            for reading in cat["torque_readings"]:
                packet["torque"]["readings"].append(
                    {
                        "source": reading["source"],
                        "pdf_page": reading["page"],
                        "stall_condition": reading["stall_condition"],
                        "rated_condition": reading["rated_condition"],
                        "stall_n_m": {k: _nm_from_kgf_cm(v) for k, v in reading["stall_kgf_cm"].items()},
                        "rated_n_m": {k: _nm_from_kgf_cm(v) for k, v in reading["rated_kgf_cm"].items()},
                        "original_kg_cm": {"stall": reading["stall_kgf_cm"], "rated": reading["rated_kgf_cm"]},
                    }
                )
            if cat.get("torque_conflict"):
                conflicts.append(
                    {
                        "field": "torque",
                        "sku": sku,
                        "detail": "C044 Akizuki and Seeed sheets print different stall and rated torque.",
                    }
                )
                gates.append(_unknown("torque", "C044 torque differs across two public sheets."))
            if cat.get("cable_conflict"):
                conflicts.append({"field": "cable_length", "readings": cat["cable_conflict"]})
        if cat.get("ratio_sources"):
            packet["sources"] = [_source_record(r["source"]) for r in cat["ratio_sources"]]
    elif cat.get("from_evidence"):
        if cat.get("ratio"):
            packet["ratio"] = {"value": cat["ratio"], "source": cat.get("evidence_citation")}
        if cat.get("mass_g") is not None:
            packet["mass"] = _si_mass(float(cat["mass_g"]), cat.get("evidence_citation") or "evidence")
        packet["sources"] = [
            {
                "issuer": cat.get("evidence_issuer"),
                "citation": cat.get("evidence_citation"),
                "kind": "supplied-evidence",
            }
        ]
        packet["certification"] = False
    else:
        packet["ratio"] = {"value": cat["ratio"], "source": cat["manual_sources"][0]}
        packet["mass"] = _si_mass(cat["mass_g"], cat["manual_sources"][0], note=cat.get("mass_note"))
        packet["torque"] = {
            "rated_n_m": cat["rated_n_m"],
            "peak_n_m": cat["peak_n_m"],
            "torque_type": cat["torque_type"],
            "measurement_condition": cat["torque_condition"],
            "manual_revision_label": "V1.0 document history, not a BOM hardware revision",
            "sources": cat["manual_sources"],
            "cn_base_written": SOURCES[cat["cn_base"]]["written"],
            "cn_v11_written": SOURCES[cat["cn_v11"]]["written"],
            "v11_rated_n_m": cat["v11_rated_n_m"],
            "v11_peak_n_m": cat["v11_peak_n_m"],
        }
        if revision is None:
            gates.append(
                _unknown(
                    "revision",
                    "BOM line has no revision. Base pages write 9/27 Nm; V1.1 pages write 12/40 Nm.",
                )
            )
            packet["torque"]["applied_to_bom"] = "unknown_until_revision_named"
        elif str(revision).upper() in {"V1.1", "1.1"}:
            packet["torque"]["applied_to_bom"] = {
                "rated_n_m": cat["v11_rated_n_m"],
                "peak_n_m": cat["v11_peak_n_m"],
                "source": cat["cn_v11"],
            }
        elif str(revision).upper() in {"BASE", "V1.0", "1.0"}:
            packet["torque"]["applied_to_bom"] = {
                "rated_n_m": cat["rated_n_m"],
                "peak_n_m": cat["peak_n_m"],
                "source": cat["manual_sources"][0],
            }
        else:
            gates.append(_unknown("revision", f"Unrecognized revision {revision!r}."))
        packet["sources"] = [_source_record(s) for s in cat["manual_sources"]]
        packet["sources"].append(_source_record(cat["cn_base"]))
        packet["sources"].append(_source_record(cat["cn_v11"]))

    if not isinstance(qty, int) or qty <= 0:
        gates.append(_unknown("qty", "Quantity must be a positive integer."))
    packet["conflicts"] = conflicts
    packet["gates"] = gates
    _apply_field_evidence(packet, sku, evidence_rows)
    packet["status"] = "gated" if packet.get("gates") or packet.get("conflicts") else "fields_recorded"
    return packet


def _compare_offer(buyer_lines: list[dict[str, Any]], offer: dict[str, Any] | None) -> dict[str, Any] | None:
    if not offer:
        return None
    if not isinstance(offer, dict):
        return {
            "ok": False,
            "reason": "Offer must be an object with vendor and lines.",
            "recovery": "Supply offer.vendor and offer.lines with sku and qty.",
        }
    vendor = offer.get("vendor") or "unnamed vendor"
    offered = offer.get("lines") or []
    mismatches: list[dict[str, Any]] = []
    buyer_by_joint = {(ln.get("joint") or ln.get("role") or ln.get("sku")): ln for ln in buyer_lines}
    offered_norm = []
    for raw in offered:
        sku, original, _ = _normalize_sku(str(raw.get("sku", "")))
        offered_norm.append({**raw, "sku": sku, "sku_original": original})
    for key, buyer in buyer_by_joint.items():
        bsku, _, _ = _normalize_sku(str(buyer.get("sku", "")))
        match = None
        for off in offered_norm:
            if (off.get("joint") or off.get("role")) == key:
                match = off
                break
        if match is None:
            for off in offered_norm:
                if off.get("sku") == bsku:
                    match = off
                    break
        if match is None:
            mismatches.append({"joint": key, "field": "sku", "buyer": bsku, "offer": None, "detail": "Offer has no matching line."})
            continue
        if match["sku"] != bsku:
            mismatches.append(
                {
                    "joint": buyer.get("joint") or buyer.get("role"),
                    "field": "sku",
                    "buyer": bsku,
                    "offer": match["sku"],
                    "detail": "Offer SKU does not match the buyer line.",
                }
            )
        if match.get("qty") not in (None, buyer.get("qty")):
            mismatches.append(
                {
                    "joint": buyer.get("joint") or buyer.get("role"),
                    "field": "qty",
                    "buyer": buyer.get("qty"),
                    "offer": match.get("qty"),
                }
            )
        if match.get("voltage_v") not in (None, buyer.get("voltage_v")) and buyer.get("voltage_v") is not None:
            mismatches.append(
                {
                    "joint": buyer.get("joint") or buyer.get("role"),
                    "field": "voltage",
                    "buyer": buyer.get("voltage_v"),
                    "offer": match.get("voltage_v"),
                }
            )
        if match.get("ratio") and buyer.get("ratio") and _ratio_key(match.get("ratio")) != _ratio_key(buyer.get("ratio")):
            mismatches.append(
                {
                    "joint": buyer.get("joint") or buyer.get("role"),
                    "field": "ratio",
                    "buyer": buyer.get("ratio"),
                    "offer": match.get("ratio"),
                }
            )
        brev = _revision_value(buyer.get("revision"))
        orev = _revision_value(match.get("revision"))
        if brev and orev and brev.upper() != orev.upper():
            mismatches.append(
                {
                    "joint": buyer.get("joint") or buyer.get("role"),
                    "field": "revision",
                    "buyer": brev,
                    "offer": orev,
                }
            )
        if brev is None and sku_needs_revision(bsku):
            mismatches.append(
                {
                    "joint": buyer.get("joint") or buyer.get("role"),
                    "field": "revision",
                    "buyer": "unknown",
                    "offer": orev or "unknown",
                    "detail": "Revision is unmarked. Catalogue torque depends on revision.",
                }
            )
    joints = {str(ln.get("joint") or ""): _normalize_sku(str(ln.get("sku", "")))[0] for ln in offered_norm}
    if joints.get("J3") == "DM-J4340-2EC" or joints.get("J4") == "DM-J4340P-2EC":
        mismatches.append(
            {
                "field": "joint_sku",
                "detail": "Offer swaps J3 and J4 suffixes against the published OpenArm BOM.",
                "buyer_J3": "DM-J4340P-2EC",
                "buyer_J4": "DM-J4340-2EC",
                "offer_J3": joints.get("J3"),
                "offer_J4": joints.get("J4"),
            }
        )
    return {
        "ok": True,
        "vendor": vendor,
        "line_count": len(offered_norm),
        "mismatches": mismatches,
        "status": "mismatch" if mismatches else "aligned",
    }


def sku_needs_revision(sku: str) -> bool:
    return sku in {"DM-J4340P-2EC", "DM-J4340-2EC"}


def _rfq(
    buyer_lines: list[dict[str, Any]],
    packets: list[dict[str, Any]],
    offer_cmp: dict[str, Any] | None,
) -> dict[str, str]:
    asks_en: list[str] = []
    asks_zh: list[str] = []
    skus = {p["sku"] for p in packets}
    if skus & {"ST-3215-C044", "ST-3215-C046"}:
        asks_en.append(
            "Please confirm the FEETECH STS3215 lines with the exact suffix, quantity, 7.4 V marking and gear ratio printed on each unit."
        )
        asks_zh.append("请确认飞特 STS3215 各行的准确后缀、数量、7.4 V 标识和每只实物上的减速比。")
        if "ST-3215-C046" in skus:
            asks_en.append(
                "One public C046 sheet prints 1:191 on the cover and 1/147 in the gear-ratio row. Please state which ratio is printed on the units you would ship, and send the sheet row you ship against."
            )
            asks_zh.append("一份公开的 C046 规格书封面写 1:191，减速比栏写 1/147。请写明拟发货物上的减速比，并提供所依据规格书对应栏。")
        if "ST-3215-C044" in skus:
            asks_en.append(
                "Two public C044 sheets print different stall torque. Please send the stall-torque row from the sheet that matches the units."
            )
            asks_zh.append("两份公开的 C044 规格书堵转扭矩不一致。请提供与实物一致的规格书堵转扭矩栏。")
    if skus & {"DM-J4340P-2EC", "DM-J4340-2EC"}:
        asks_en.append(
            "Please keep J3 DM-J4340P-2EC and J4 DM-J4340-2EC as separate lines. The published BOM does not name a hardware revision. Unmarked manufacturer pages write 9 N.m rated and 27 N.m peak. Pages labeled V1.1 write 12 N.m rated and 40 N.m peak. Please state the revision printed on each motor."
        )
        asks_zh.append(
            "请将 J3 的 DM-J4340P-2EC 与 J4 的 DM-J4340-2EC 分成两行。公开物料清单未写硬件版本。未标版本的厂家页面写额定 9 N.m、峰值 27 N.m。标为 V1.1 的页面写额定 12 N.m、峰值 40 N.m。请写明每台电机上的版本。"
        )
    if offer_cmp and offer_cmp.get("mismatches"):
        vendor = offer_cmp.get("vendor")
        asks_en.append(f"The offer from {vendor} does not match the bill of materials. Please correct:")
        asks_zh.append(f"供应商 {vendor} 的报价与物料清单不一致。请更正：")
        for mm in offer_cmp["mismatches"]:
            label = mm.get("joint") or mm.get("field")
            if mm.get("buyer") is not None or mm.get("offer") is not None:
                asks_en.append(f"{label}: buyer {mm.get('buyer')}; offer {mm.get('offer')}.")
                asks_zh.append(f"{label}：买方 {mm.get('buyer')}；报价 {mm.get('offer')}。")
            elif mm.get("field") == "joint_sku":
                asks_en.append(
                    "Keep J3 as DM-J4340P-2EC and J4 as DM-J4340-2EC. The offer currently reverses those suffixes."
                )
                asks_zh.append("请保持 J3 为 DM-J4340P-2EC、J4 为 DM-J4340-2EC。当前报价把这两个后缀对调了。")
            elif mm.get("detail"):
                asks_en.append(str(mm["detail"]))
                asks_zh.append(str(mm["detail"]))
    if any(p.get("low_confidence") for p in packets):
        asks_en.append("One or more input lines are low confidence. Please restate SKU, quantity, voltage and revision.")
        asks_zh.append("部分输入行置信度偏低。请重新写明型号、数量、电压和版本。")
    if not asks_en:
        bits = []
        for line in buyer_lines:
            bits.append(f"{line.get('sku')} qty {line.get('qty')}")
        asks_en.append("Please confirm these lines with exact SKU, quantity, voltage, ratio and revision: " + "; ".join(bits) + ".")
        asks_zh.append("请按准确型号、数量、电压、减速比和版本确认以下各行：" + "；".join(bits) + "。")
    return {"en": " ".join(asks_en), "zh": "".join(asks_zh)}


def _missing_spec_fields(spec: dict[str, Any] | None) -> list[str]:
    if not spec:
        return ["authorized_specification"] + list(SIM_REQUIRED)
    missing: list[str] = []
    if spec.get("authorized") is not True:
        missing.append("authorized_specification")
    links = spec.get("links") or []
    joints = spec.get("joints") or []
    if not links or any(not link.get("name") for link in links):
        missing.append("link_names")
    if not links or any(link.get("mass_kg") is None for link in links):
        missing.append("link_mass_kg")
    inertia_keys = ("ixx", "iyy", "izz", "ixy", "ixz", "iyz")
    if not links or any(not isinstance(link.get("inertia"), dict) or any(link["inertia"].get(k) is None for k in inertia_keys) for link in links):
        missing.append("inertia_tensor")
    if not joints or any(not joint.get("name") for joint in joints):
        missing.append("joint_names")
    if not joints or any(not joint.get("parent") or not joint.get("child") for joint in joints):
        missing.append("joint_parent_child")
    if not joints or any(joint.get("origin_xyz") is None for joint in joints):
        missing.append("joint_origins")
    if not joints or any(joint.get("axis_xyz") is None for joint in joints):
        missing.append("joint_axes")
    if not joints or any(
        not isinstance(joint.get("limit"), dict)
        or any(joint["limit"].get(k) is None for k in ("lower", "upper", "effort", "velocity"))
        for joint in joints
    ):
        missing.append("joint_limits")
    if not joints or any(not joint.get("type") for joint in joints):
        missing.append("joint_types")
    geoms = spec.get("geoms")
    if not geoms:
        missing.append("link_geometry")
    return missing


def _fmt_xyz(values: Any) -> str:
    if isinstance(values, str):
        return values
    return " ".join(str(v) for v in values)


def emit_urdf(spec: dict[str, Any]) -> str:
    robot = ET.Element("robot", {"name": str(spec.get("name") or "buyer_authorized_spec")})
    comment = ET.Comment(" Built only from buyer authorised numeric fields. Not a certification. ")
    robot.append(comment)
    for link in spec["links"]:
        link_el = ET.SubElement(robot, "link", {"name": str(link["name"])})
        inertial = ET.SubElement(link_el, "inertial")
        if link.get("origin_xyz") is not None:
            origin_attr = {"xyz": _fmt_xyz(link["origin_xyz"])}
            if link.get("origin_rpy") is not None:
                origin_attr["rpy"] = _fmt_xyz(link["origin_rpy"])
            ET.SubElement(inertial, "origin", origin_attr)
        ET.SubElement(inertial, "mass", {"value": str(link["mass_kg"])})
        inertia = link["inertia"]
        ET.SubElement(
            inertial,
            "inertia",
            {k: str(inertia[k]) for k in ("ixx", "iyy", "izz", "ixy", "ixz", "iyz")},
        )
    for joint in spec["joints"]:
        joint_el = ET.SubElement(robot, "joint", {"name": str(joint["name"]), "type": str(joint["type"])})
        ET.SubElement(joint_el, "parent", {"link": str(joint["parent"])})
        ET.SubElement(joint_el, "child", {"link": str(joint["child"])})
        origin_attr = {"xyz": _fmt_xyz(joint["origin_xyz"])}
        if joint.get("origin_rpy") is not None:
            origin_attr["rpy"] = _fmt_xyz(joint["origin_rpy"])
        ET.SubElement(joint_el, "origin", origin_attr)
        ET.SubElement(joint_el, "axis", {"xyz": _fmt_xyz(joint["axis_xyz"])})
        lim = joint["limit"]
        ET.SubElement(
            joint_el,
            "limit",
            {
                "lower": str(lim["lower"]),
                "upper": str(lim["upper"]),
                "effort": str(lim["effort"]),
                "velocity": str(lim["velocity"]),
            },
        )
    xml = ET.tostring(robot, encoding="unicode")
    return '<?xml version="1.0"?>\n' + xml + "\n"


def emit_mjcf(spec: dict[str, Any]) -> str:
    root = ET.Element("mujoco", {"model": str(spec.get("name") or "buyer_authorized_spec")})
    root.append(ET.Comment(" Built only from buyer authorised numeric fields. Not a certification. "))
    if spec.get("angle_unit"):
        ET.SubElement(root, "compiler", {"angle": str(spec["angle_unit"])})
    world = ET.SubElement(root, "worldbody")
    bodies: dict[str, ET.Element] = {}
    child_of = {j["child"]: j for j in spec["joints"]}
    pending = list(spec["links"])
    while pending:
        progressed = False
        for link in list(pending):
            parent_joint = child_of.get(link["name"])
            parent_name = parent_joint["parent"] if parent_joint else None
            if parent_name and parent_name not in bodies:
                continue
            container = bodies[parent_name] if parent_name in bodies else world
            body_attr = {"name": str(link["name"])}
            if parent_joint:
                body_attr["pos"] = _fmt_xyz(parent_joint["origin_xyz"])
            elif link.get("origin_xyz") is not None:
                body_attr["pos"] = _fmt_xyz(link["origin_xyz"])
            body = ET.SubElement(container, "body", body_attr)
            inertia = link["inertia"]
            inertial_attr = {
                "mass": str(link["mass_kg"]),
                "fullinertia": " ".join(str(inertia[k]) for k in ("ixx", "iyy", "izz", "ixy", "ixz", "iyz")),
            }
            if link.get("origin_xyz") is not None:
                inertial_attr["pos"] = _fmt_xyz(link["origin_xyz"])
            ET.SubElement(body, "inertial", inertial_attr)
            pending.remove(link)
            progressed = True
            bodies[link["name"]] = body
        if not progressed:
            break
    for link in spec["links"]:
        body = bodies.get(link["name"])
        parent_joint = child_of.get(link["name"])
        if body is None:
            continue
        if parent_joint:
            lim = parent_joint["limit"]
            jtype = str(parent_joint["type"])
            mj_type = {"revolute": "hinge", "hinge": "hinge", "prismatic": "slide", "slide": "slide"}.get(jtype, jtype)
            ET.SubElement(
                body,
                "joint",
                {
                    "name": str(parent_joint["name"]),
                    "type": mj_type,
                    "axis": _fmt_xyz(parent_joint["axis_xyz"]),
                    "range": f"{lim['lower']} {lim['upper']}",
                },
            )
        bodies[link["name"]] = body
    for geom in spec.get("geoms") or []:
        body = bodies.get(geom.get("link"))
        if body is None:
            continue
        attrs = {"type": str(geom["type"])}
        if geom.get("size") is not None:
            attrs["size"] = _fmt_xyz(geom["size"]) if not isinstance(geom["size"], str) else geom["size"]
        ET.SubElement(body, "geom", attrs)
    xml = ET.tostring(root, encoding="unicode")
    return '<?xml version="1.0"?>\n' + xml + "\n"


def parse_urdf(xml_text: str) -> dict[str, Any]:
    root = ET.fromstring(xml_text)
    if root.tag != "robot":
        raise ValueError("URDF root must be robot")
    links = []
    for el in root.findall("link"):
        mass = el.find("./inertial/mass")
        inertia = el.find("./inertial/inertia")
        links.append(
            {
                "name": el.attrib.get("name"),
                "mass": None if mass is None else mass.attrib.get("value"),
                "inertia": None if inertia is None else dict(inertia.attrib),
            }
        )
    joints = []
    for el in root.findall("joint"):
        axis = el.find("axis")
        limit = el.find("limit")
        origin = el.find("origin")
        joints.append(
            {
                "name": el.attrib.get("name"),
                "type": el.attrib.get("type"),
                "axis": None if axis is None else axis.attrib.get("xyz"),
                "origin": None if origin is None else origin.attrib.get("xyz"),
                "limit": None if limit is None else dict(limit.attrib),
            }
        )
    return {
        "root": root.tag,
        "name": root.attrib.get("name"),
        "links": [item["name"] for item in links],
        "joints": [item["name"] for item in joints],
        "link_fields": links,
        "joint_fields": joints,
    }


def parse_mjcf(xml_text: str) -> dict[str, Any]:
    root = ET.fromstring(xml_text)
    if root.tag != "mujoco":
        raise ValueError("MJCF root must be mujoco")
    bodies = []
    for el in root.findall(".//body"):
        inertial = el.find("inertial")
        bodies.append(
            {
                "name": el.attrib.get("name"),
                "pos": el.attrib.get("pos"),
                "mass": None if inertial is None else inertial.attrib.get("mass"),
                "diaginertia": None if inertial is None else inertial.attrib.get("diaginertia"),
                "fullinertia": None if inertial is None else inertial.attrib.get("fullinertia"),
            }
        )
    joints = []
    for el in root.findall(".//joint"):
        joints.append(
            {
                "name": el.attrib.get("name"),
                "axis": el.attrib.get("axis"),
                "range": el.attrib.get("range"),
            }
        )
    geoms = [{"type": el.attrib.get("type"), "size": el.attrib.get("size")} for el in root.findall(".//geom")]
    return {
        "root": root.tag,
        "model": root.attrib.get("model"),
        "bodies": [item["name"] for item in bodies],
        "joints": [item["name"] for item in joints],
        "body_fields": bodies,
        "joint_fields": joints,
        "geoms": geoms,
    }


def _simulator_block(spec: dict[str, Any] | None) -> dict[str, Any]:
    fixture = {
        "label": "FICTIONAL parser-positive fixture. Not a real part.",
        "urdf": FICTIONAL_URDF,
        "mjcf": FICTIONAL_MJCF,
        "parsed": {"urdf": parse_urdf(FICTIONAL_URDF), "mjcf": parse_mjcf(FICTIONAL_MJCF)},
    }
    missing = _missing_spec_fields(spec)
    # Geometry is required for MJCF completeness. URDF can emit without geom if other fields exist.
    urdf_missing = [f for f in missing if f != "link_geometry"]
    if spec and spec.get("authorized") is True and not urdf_missing:
        urdf = emit_urdf(spec)
        parsed_urdf = parse_urdf(urdf)
        mjcf = None
        parsed_mjcf = None
        mjcf_status = "gated"
        if "link_geometry" not in missing:
            mjcf = emit_mjcf(spec)
            parsed_mjcf = parse_mjcf(mjcf)
            mjcf_status = "emitted"
        return {
            "status": "emitted" if mjcf_status == "emitted" else "partial",
            "missing_fields": missing,
            "urdf": urdf,
            "mjcf": mjcf,
            "urdf_parsed": parsed_urdf,
            "mjcf_parsed": parsed_mjcf,
            "source": spec.get("citation") or spec.get("source"),
            "certification": False,
            "fictional_fixture": fixture,
            "parser": "xml.etree.ElementTree",
        }
    return {
        "status": "gated",
        "missing_fields": missing,
        "urdf": None,
        "mjcf": None,
        "reason": "Authorised specification is absent or incomplete. No default geometry, axes, inertia or limits were invented.",
        "fictional_fixture": fixture,
        "parser": "xml.etree.ElementTree",
    }


def _citation_records(packets: list[dict[str, Any]], example_id: str) -> list[dict[str, Any]]:
    ids: list[str] = []
    skus = {p["sku"] for p in packets}
    if example_id == "openarm_j3_j4" or skus & {"DM-J4340P-2EC", "DM-J4340-2EC"}:
        ids.extend(["openarm_bom_xlsx", "openarm_motor_en", "j4340p_en", "j4340_en", "damiao_cn_j4340p", "damiao_cn_j4340", "damiao_cn_j4340p_v11", "damiao_cn_j4340_v11"])
    if example_id == "so101_leader" or skus & {"ST-3215-C044", "ST-3215-C046"}:
        ids.extend(["so101_readme", "issue_161", "c044_akizuki", "c044_seeed", "c046_akizuki", "c046_seeed"])
    seen = set()
    records = []
    for source_id in ids:
        if source_id in seen or source_id not in SOURCES:
            continue
        seen.add(source_id)
        records.append(_source_record(source_id))
    return records


def _collect_citations(packets: list[dict[str, Any]], example_id: str, payload: dict[str, Any]) -> list[str]:
    found: set[str] = set()
    for packet in packets:
        for src in packet.get("sources") or []:
            if isinstance(src, dict):
                url = src.get("url") or src.get("citation")
                if url:
                    found.add(url)
        alias = packet.get("alias") or {}
        citation = (alias.get("citation") or {}).get("url")
        if citation:
            found.add(citation)
    skus = {p["sku"] for p in packets}
    if example_id == "openarm_j3_j4" or skus & {"DM-J4340P-2EC", "DM-J4340-2EC"}:
        found.add(SOURCES["openarm_bom_xlsx"]["url"])
        found.add(SOURCES["openarm_motor_en"]["url"])
    if example_id == "so101_leader" or skus & {"ST-3215-C044", "ST-3215-C046"}:
        found.add(SOURCES["so101_readme"]["url"])
        found.add(SOURCES["issue_161"]["url"])
    for row in payload.get("citations") or []:
        if isinstance(row, dict) and row.get("url"):
            found.add(row["url"])
        elif isinstance(row, str):
            found.add(row)
    spec = payload.get("specification") or {}
    if spec.get("citation"):
        found.add(spec["citation"])
    return sorted(found)


def _eligible(packet: dict[str, Any]) -> bool:
    if packet.get("status") == "unknown_sku":
        return False
    if packet.get("low_confidence"):
        return False
    blocking = {g.get("field") for g in packet.get("gates") or []}
    if blocking & {"sku", "qty", "revision", "ratio", "confidence", "torque"}:
        return False
    if packet.get("conflicts"):
        return False
    if not isinstance(packet.get("qty"), int) or packet["qty"] <= 0:
        return False
    return True


def _solver_handoff(packets: list[dict[str, Any]]) -> dict[str, Any]:
    eligible = []
    held = []
    for packet in packets:
        row = {
            "sku": packet["sku"],
            "qty": packet.get("qty"),
            "joint": packet.get("joint"),
            "revision": packet.get("revision"),
            "voltage_v": (packet.get("voltage") or {}).get("value_v"),
            "ratio": (packet.get("ratio") or {}).get("value"),
            "mass_kg": (packet.get("mass") or {}).get("value_kg"),
        }
        if _eligible(packet):
            eligible.append(row)
        else:
            held.append(
                {
                    "sku": packet["sku"],
                    "joint": packet.get("joint"),
                    "reasons": [g.get("field") for g in packet.get("gates") or []]
                    + [c.get("field") for c in packet.get("conflicts") or []],
                }
            )
    return {
        "schema": "pilot-hardware-solver-handoff.v1",
        "eligible_lines": eligible,
        "held_lines": held,
        "note": "Only lines with resolved identity, quantity and unconflicted required fields.",
    }


def source_deltas(example_id: str) -> list[dict[str, Any]]:
    if example_id == "so101_leader":
        return [
            {
                "id": "c046_cover_vs_table",
                "sku": "ST-3215-C046",
                "delta": "Akizuki cover 1:191 vs table 1/147; Seeed cover and table 1/147.",
                "pages": {"akizuki_cover": 1, "akizuki_table": 7, "seeed_cover": 1, "seeed_table": 4},
            },
            {
                "id": "c044_torque_sheets",
                "sku": "ST-3215-C044",
                "delta": "Akizuki 7.4 V stall 16 kg.cm and rated 5.2 kg.cm; Seeed 7.4 V stall 27.4 kg.cm and rated 9 kg.cm.",
                "pages": {"akizuki": 5, "seeed": 3},
            },
            {
                "id": "c044_ratio_agree",
                "sku": "ST-3215-C044",
                "delta": "Both public C044 sheets print 1:191 on the cover and 1/191 in the table.",
            },
            {
                "id": "readme_qty",
                "delta": "SO-ARM100 README lists C044 qty 2 at 7.4 V 1/191 and C046 qty 3 at 7.4 V 1/147.",
                "source": _source_record("so101_readme"),
            },
        ]
    return [
        {
            "id": "bom_j3_j4_split",
            "delta": "OpenArm XLSX lists J3 DM-J4340P-2EC qty 2 and J4 DM-J4340-2EC qty 2. Neither line names a revision.",
            "sha256": SOURCES["openarm_bom_xlsx"]["sha256"],
        },
        {
            "id": "p_vs_non_p_mass",
            "delta": "J4340P manuals list about 375 g and 56.5 mm height; J4340 manuals list about 362 g and 53.3 mm height.",
        },
        {
            "id": "openarm_series_table",
            "delta": "OpenArm motor page groups DM4340 series at 9/27 N.m, 40:1, 362 g, 53.3 mm, matching J4340 not J4340P.",
            "source": _source_record("openarm_motor_en"),
        },
        {
            "id": "revision_text",
            "delta": "Unmarked Chinese pages write 9/27 Nm for both suffixes. V1.1 pages write 12/40 Nm for both suffixes. BOM revision stays unknown.",
        },
        {
            "id": "v11_on_other_line",
            "delta": "The same BOM writes V1.1 only on J5-J8 DM-J4310-2EC V1.1, not on J3 or J4.",
        },
    ]


def next_ask(example_id: str) -> dict[str, str]:
    example = EXAMPLES[example_id]
    packets = [_line_packet(line, []) for line in example["lines"]]
    rfq = _rfq(example["lines"], packets, None)
    question = {
        "so101_leader": "Which gear ratio is printed on the C046 units, 1/191 or 1/147, and which stall-torque row matches the C044 units?",
        "openarm_j3_j4": "Which revision is printed on the J3 DM-J4340P-2EC and J4 DM-J4340-2EC motors, and can you keep those suffixes on separate lines?",
    }[example_id]
    return {"en": rfq["en"], "zh": rfq["zh"], "question": question}


def _load_lines(payload: dict[str, Any]) -> tuple[list[dict[str, Any]] | None, str, str, str | None]:
    example_id = payload.get("example")
    if example_id and example_id in EXAMPLES and not payload.get("lines"):
        base = deepcopy(EXAMPLES[example_id])
        return base["lines"], base["buyer"], example_id, None
    lines = payload.get("lines") or []
    buyer = payload.get("buyer") or "unspecified"
    example_id = example_id or payload.get("buyer_id") or "custom"
    if not lines:
        return None, buyer, example_id, "compile needs lines or a known example."
    return lines, buyer, example_id, None


def compile_packet(payload: dict[str, Any]) -> dict[str, Any]:
    if payload.get("remote"):
        return _refuse("compile is local only.", "Call compile with a local payload and remote unset.")
    unit_err = _check_units(payload)
    if unit_err:
        return unit_err
    loaded, buyer, example_id, err = _load_lines(payload)
    if err:
        return _refuse(err, "Supply example so101_leader or openarm_j3_j4, or explicit lines.")
    lines_in = loaded or []
    evidence_rows = list(payload.get("evidence") or [])
    lines, duplicate_notes = _merge_duplicates(lines_in)

    joints = {str(line.get("joint") or ""): _normalize_sku(str(line.get("sku", "")))[0] for line in lines}
    if joints.get("J3") == "DM-J4340-2EC" or joints.get("J4") == "DM-J4340P-2EC":
        return _refuse(
            "J3 and J4 suffixes were swapped or merged against the published BOM.",
            "Use J3 DM-J4340P-2EC qty 2 and J4 DM-J4340-2EC qty 2.",
            bom_sha256=SOURCES["openarm_bom_xlsx"]["sha256"],
        )
    packets = [_line_packet(line, evidence_rows) for line in lines]
    # After trusted revision evidence, refill DAMIAO applied torque if revision is now named.
    for packet, line in zip(packets, lines):
        if packet.get("revision") not in (None, "unknown") and sku_needs_revision(packet["sku"]):
            refreshed = _line_packet({**line, "revision": packet["revision"]}, evidence_rows)
            packet.update({k: refreshed[k] for k in ("torque", "gates", "conflicts", "status", "revision") if k in refreshed})
            if packet.get("evidence_applied"):
                packet["gates"] = [g for g in packet.get("gates") or [] if g.get("field") != "revision"]
                packet["status"] = "gated" if packet.get("gates") or packet.get("conflicts") else "fields_recorded"

    skus = [p["sku"] for p in packets]
    merge_conflict = None
    if "DM-J4340P-2EC" in skus and "DM-J4340-2EC" in skus:
        merge_conflict = "J3 P and J4 non-P stay separate. Series-table values are not copied across suffixes."
    if example_id == "openarm_j3_j4" and set(skus) != {"DM-J4340P-2EC", "DM-J4340-2EC"}:
        return _refuse(
            "OpenArm J3/J4 packet requires both distinct suffixes.",
            "Compile J3 DM-J4340P-2EC and J4 DM-J4340-2EC as separate lines.",
        )

    offer = payload.get("offer")
    offer_cmp = _compare_offer(lines, offer if isinstance(offer, dict) else None)
    if offer is not None and not isinstance(offer, dict):
        return _refuse(
            "Offer must be an object with vendor and lines.",
            "Supply offer.vendor and offer.lines from the quoting supplier.",
        )
    if offer_cmp and offer_cmp.get("ok") is False:
        return _refuse(offer_cmp["reason"], offer_cmp["recovery"])

    sim = _simulator_block(payload.get("specification"))
    rfq = _rfq(lines, packets, offer_cmp)
    roundtrip_input = {
        "buyer": buyer,
        "lines": [
            {
                "sku": p.get("sku_original") or p["sku"],
                "qty": p.get("qty"),
                "joint": p.get("joint"),
                "revision": None if p.get("revision") == "unknown" else p.get("revision"),
                "voltage_v": (p.get("voltage") or {}).get("value_v"),
                "ratio": (p.get("ratio") or {}).get("project_claim") or (p.get("ratio") or {}).get("value"),
            }
            for p in packets
        ],
        "evidence": evidence_rows,
        "offer": offer if isinstance(offer, dict) else None,
        "specification": payload.get("specification"),
    }
    return {
        "ok": True,
        "schema": SCHEMA,
        "operation": "compile",
        "buyer": buyer,
        "example": example_id,
        "lines": packets,
        "duplicates": duplicate_notes,
        "suffix_separation": merge_conflict,
        "offer": offer_cmp,
        "si": {
            "mass_unit": "kg",
            "torque_unit": "N.m",
            "voltage_unit": "V",
            "kgf_cm_to_n_m": KGF_CM_TO_N_M,
        },
        "rfq": rfq,
        "solver_handoff": _solver_handoff(packets),
        "simulator": sim,
        "parser_fixture_readback": sim["fictional_fixture"]["parsed"],
        "roundtrip_input": roundtrip_input,
        "citations": _collect_citations(packets, example_id, payload),
        "citation_records": _citation_records(packets, example_id),
        "limits": [
            "This packet records supplied and catalog fields. It is not a physical certification.",
            "Unmarked revision stays unknown.",
            "Sibling SKU values are not copied.",
            "Simulator files are emitted only from an authorised specification with explicit numeric fields.",
        ],
    }


def sample_packet(payload: dict[str, Any]) -> dict[str, Any]:
    example_id = payload.get("example") or payload.get("buyer_id")
    if example_id not in EXAMPLES:
        skus = {_normalize_sku(str(l.get("sku", "")))[0] for l in payload.get("lines") or []}
        if skus & {"ST-3215-C044", "ST-3215-C046"}:
            example_id = "so101_leader"
        elif skus & {"DM-J4340P-2EC", "DM-J4340-2EC"}:
            example_id = "openarm_j3_j4"
        else:
            return _refuse(
                "sample needs example so101_leader or openarm_j3_j4.",
                "Pass example with one of the two supplied buyer cases.",
            )
    example = EXAMPLES[example_id]
    return {
        "ok": True,
        "schema": SCHEMA,
        "operation": "sample",
        "example": example_id,
        "buyer": example["buyer"],
        "need": example["need"],
        "project_claim": example["project_claim"],
        "source_deltas": source_deltas(example_id),
        "next_ask": next_ask(example_id),
        "sources_used": sorted(
            {d.get("source", {}).get("url") for d in source_deltas(example_id) if isinstance(d.get("source"), dict)}
            | {
                SOURCES["issue_161"]["url"],
                SOURCES["openarm_bom_xlsx"]["url"] if example_id == "openarm_j3_j4" else SOURCES["so101_readme"]["url"],
            }
        ),
    }


def roundtrip_packet(payload: dict[str, Any]) -> dict[str, Any]:
    compiled = payload if payload.get("roundtrip_input") else compile_packet(payload)
    if not compiled.get("ok"):
        return compiled
    again = compile_packet(compiled["roundtrip_input"])
    if not again.get("ok"):
        return again
    keys = ("sku", "qty", "revision")
    left = [{k: line.get(k) for k in keys} for line in compiled["lines"]]
    right = [{k: line.get(k) for k in keys} for line in again["lines"]]
    return {
        "ok": left == right,
        "schema": SCHEMA,
        "operation": "roundtrip",
        "match": left == right,
        "first": left,
        "second": right,
        "citations_first": compiled.get("citations"),
        "citations_second": again.get("citations"),
        "packet": again,
    }


def handle(operation: str, payload: dict) -> dict:
    if not isinstance(payload, dict):
        return _refuse("payload must be a dict", "Pass a JSON object.")
    op = (operation or "").strip().lower()
    if op == "sample":
        return sample_packet(payload)
    if op == "compile":
        return compile_packet(payload)
    if op == "roundtrip":
        return roundtrip_packet(payload)
    return _refuse(f"Unknown operation {operation!r}.", "Use sample, compile or roundtrip.")


def _read_json(path: str) -> dict[str, Any]:
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError):
        raise ValueError("unreadable") from None
    if not isinstance(data, dict):
        raise ValueError("unreadable")
    return data


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="offline hardware packet compiler")
    parser.add_argument("operation", choices=["sample", "compile", "roundtrip"])
    parser.add_argument("--example", choices=sorted(EXAMPLES), default=None)
    parser.add_argument("--input", default=None, help="JSON packet path")
    parser.add_argument("--out", default=None, help="Write JSON result to this path")
    args = parser.parse_args(argv)
    try:
        payload: dict[str, Any] = {}
        if args.input:
            payload = _read_json(args.input)
        if args.example:
            payload["example"] = args.example
        if args.operation == "sample" and not payload.get("example") and not payload.get("lines"):
            sys.stderr.write("The request was refused.\n")
            raise SystemExit(2)
        if args.operation in {"compile", "roundtrip"} and not payload:
            sys.stderr.write("The request was refused.\n")
            raise SystemExit(2)
        result = handle(args.operation, payload)
        text = json.dumps(result, ensure_ascii=False, indent=2)
        if args.out:
            with open(args.out, "w", encoding="utf-8") as fh:
                fh.write(text + "\n")
        else:
            print(text)
        if not result.get("ok"):
            raise SystemExit(2)
    except SystemExit:
        raise
    except Exception:
        sys.stderr.write("The request was refused.\n")
        raise SystemExit(2)


if __name__ == "__main__":
    main()
