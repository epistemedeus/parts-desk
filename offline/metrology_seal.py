#!/usr/bin/env python3
"""Portable evidence-manifest verifier for public metrology claims.

Uses hashlib SHA-256 and the cryptography package Ed25519 implementation.
Does not fetch URLs, does not hold a keychain, and does not treat a local
signature as factory verification, GSXT registration, or a physical lot test.
"""

from __future__ import annotations

import base64
import hashlib
import json
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

SCHEMA = "pilot.metrology.seal.v1"
ENVELOPE_SCHEMA = "pilot.metrology.seal.envelope.v1"
ALG = "Ed25519"
MARKING_TEST = "TEST FIXTURE ONLY. Not a live organization signature."
MARKING_SPECIMEN = "PUBLIC SPECIMEN. Unsigned. Not a live organization signature."

CLAIM_KINDS = (
    "gsxt_registration",
    "catalog_torque_label",
    "bom_line",
    "project_parts",
    "dossier_issuer_signature",
    "physical_lot_measurement",
)


def canonical_bytes(value: Any) -> bytes:
    """Sorted-key compact JSON, UTF-8. Arrays keep caller order unless sorted later."""
    return json.dumps(
        _canon_ready(value),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def digest_manifest(manifest: dict) -> str:
    return sha256_hex(canonical_bytes(normalize_manifest(manifest)))


def normalize_manifest(manifest: dict) -> dict:
    if not isinstance(manifest, dict):
        raise ValueError("manifest must be an object")
    out = json.loads(canonical_bytes(manifest).decode("utf-8"))
    sources = out.get("sources")
    claims = out.get("claims")
    if isinstance(sources, list):
        out["sources"] = sorted(sources, key=lambda row: str(row.get("id", "")))
    if isinstance(claims, list):
        out["claims"] = sorted(claims, key=lambda row: str(row.get("id", "")))
    return out


def _canon_ready(value: Any) -> Any:
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")):
            raise ValueError("non-finite number")
        return value
    if isinstance(value, list):
        return [_canon_ready(v) for v in value]
    if isinstance(value, dict):
        ready = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise ValueError("object keys must be strings")
            ready[key] = _canon_ready(item)
        return ready
    raise ValueError("unsupported JSON type: " + type(value).__name__)


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _unb64(text: str) -> bytes:
    return base64.b64decode(text.encode("ascii"), validate=True)


def public_key_from_raw(raw: bytes) -> Ed25519PublicKey:
    if len(raw) != 32:
        raise ValueError("Ed25519 public key must be 32 raw bytes")
    return Ed25519PublicKey.from_public_bytes(raw)


def sign_canonical(manifest: dict, private_key_raw: bytes) -> dict:
    """Local signing adapter. Signs exact canonical manifest bytes. No key logging."""
    if len(private_key_raw) != 32:
        raise ValueError("Ed25519 private key must be 32 raw bytes")
    normalized = normalize_manifest(manifest)
    message = canonical_bytes(normalized)
    key = Ed25519PrivateKey.from_private_bytes(private_key_raw)
    signature = key.sign(message)
    return {
        "schema": ENVELOPE_SCHEMA,
        "alg": ALG,
        "kid": normalized.get("issuer", {}).get("kid"),
        "issuer_id": normalized.get("issuer", {}).get("id"),
        "manifest": normalized,
        "manifest_sha256": sha256_hex(message),
        "signature_b64": _b64(signature),
        "marking": normalized.get("marking"),
    }


def specimen() -> dict:
    """Public unsigned specimen built from cited public records. No live fetch."""
    sources = [
        {
            "id": "src-soarm-readme",
            "kind": "project-parts-list",
            "url": "https://github.com/TheRobotStudio/SO-ARM100/blob/141aea7bcac2744d92998e30268c413202a56f96/README.md#L79-L83",
            "sha256": "ee75dc2645fa1f509c41fc7d58c11a8098c4d5b497a86acdfe04bb2d56c519ef",
            "bytes": 26875,
            "excerpt": "STS3215 Servo 7.4V, 1/191 gear (C044) amount 2; STS3215 Servo 7.4V, 1/147 gear (C046) amount 3",
        },
        {
            "id": "src-soarm-issue-161",
            "kind": "project-issue",
            "url": "https://github.com/TheRobotStudio/SO-ARM100/issues/161",
            "sha256": "58366226559e1ca92703020a2ffac6b2a493fdbdeffa30a7e4b91174c0b7899c",
            "bytes": 472,
            "excerpt": "two of the servo motors are unavailable on Alibaba (C044 and C046)",
        },
        {
            "id": "src-c044-akizuki-pdf",
            "kind": "distributor-datasheet",
            "url": "https://akizukidenshi.com/goodsaffix/ST-3215-C044%20SEPC.pdf",
            "sha256": "10a23c3c12221d0cfd7d4d031cf93750d6ad86f129c91cb549bfbc89dd6464df",
            "bytes": 583975,
            "excerpt": "Dated receipt fields: MODEL ST-3215-C044, cover 1:191, table 1/191",
        },
        {
            "id": "src-c046-akizuki-pdf",
            "kind": "distributor-datasheet",
            "url": "https://akizukidenshi.com/goodsaffix/ST-3215-C046%20SEPC.pdf",
            "sha256": "0ae6bb53f7f361aaf363145daacc5b44536a31137c2d5aede3dc45f62aa99c2c",
            "bytes": 1502419,
            "excerpt": "Dated receipt fields: MODEL ST-3215-C046, cover 1:191, table 1/147, within_file conflict",
        },
        {
            "id": "src-c046-seeed-pdf",
            "kind": "distributor-datasheet",
            "url": "https://files.seeedstudio.com/products/Feetech/101090142_Feetech_ST-3215-C046_Datasheet.pdf",
            "sha256": "f6a82984f80d8017b9500c6e5827ba7d18682492211260b9da048d7a37e8769c",
            "bytes": 608248,
            "excerpt": "Dated receipt fields: MODEL ST-3215-C046, cover 1:147, table 1/147",
        },
        {
            "id": "src-c044-seeed-pdf",
            "kind": "distributor-datasheet",
            "url": "https://files.seeedstudio.com/products/Feetech/101090141_Feetech_ST-3215-C044_Datasheet.pdf",
            "sha256": "6e3a92b7dd77fe5fcd734c4db0f12d341130aa6f84c2eaad67833c18cafb4d4e",
            "bytes": 595495,
            "excerpt": "Dated receipt fields: MODEL ST-3215-C044, cover 1:191, table 1/191",
        },
        {
            "id": "src-openarm-bom-csv",
            "kind": "project-bom",
            "url": "https://docs.google.com/spreadsheets/d/15p1PYmEKcDmnYQ5Hy_trM8gIoFCADF5a/export?format=csv",
            "sha256": "c71c4ca2a6666f9477539d5b99dfe16ecbfebdc255f8bd986cf888a2a1f16a07",
            "bytes": 4308,
            "excerpt": "2,J3 motor,DM-J4340P-2EC,2,DAMIAO | 3,J4 motor,DM-J4340-2EC,2,DAMIAO",
        },
        {
            "id": "src-openarm-motor-en",
            "kind": "project-motor-page",
            "url": "https://docs.openarm.dev/hardware/openarm-2.0/motor/",
            "sha256": "574417c46f91524150194f7f974a022adf5a41a40665a8512873284f5facddf1",
            "bytes": 21012,
            "excerpt": "DM4340 series rated torque 9 N.m, peak torque 27 N.m. Datasheet of DM-J4340-2EC, Drawing of DM-J4340P-2EC",
        },
        {
            "id": "src-openarm-motor-ja",
            "kind": "project-motor-page",
            "url": "https://docs.openarm.dev/ja/hardware/openarm-2.0/motor/",
            "sha256": "b55ad91ab9355a236c8a64cdf3b8746c228d7c8afcf44f99eb1916c3f112d4a6",
            "bytes": 21878,
            "excerpt": "DM4340シリーズ 定格トルク 9 N.m, 最大トルク 27 N.m",
        },
        {
            "id": "src-damiao-4340p-en",
            "kind": "manufacturer-manual-en",
            "url": "https://damiao.enactic.ai/en/products/hardware/dm-j4340p-2ec-v1.0/",
            "sha256": "69a4366a0575d69f3580cb50a0046f1282a19c7d3f3db4d564f3bc4ccd3e64be",
            "bytes": 52502,
            "excerpt": "DM-J4340P-2EC V1.0 Rated torque 9NM Peak torque 27NM",
        },
        {
            "id": "src-damiao-4340-en",
            "kind": "manufacturer-manual-en",
            "url": "https://damiao.enactic.ai/en/products/hardware/dm-j4340-2ec-v1.0/",
            "sha256": "586e2edfb0ab51cc8aacc3b810370c064bd11240b4ebe8d58060ac4620149906",
            "bytes": 37702,
            "excerpt": "DM-J4340-2EC V1.0 Rated torque 9NM Peak torque 27NM",
        },
        {
            "id": "src-damiao-4340p-ja",
            "kind": "manufacturer-manual-ja",
            "url": "https://damiao.enactic.ai/products/hardware/dm-j4340p-2ec-v1.0/",
            "sha256": "e64ce1b4ea1053b6cad23beea12c967fc7c386f2d5f994c7fbeac4d80f3c1b0d",
            "bytes": 58526,
            "excerpt": "DM-J4340P-2EC 定格トルク 9NM ピークトルク 27NM",
        },
        {
            "id": "src-damiao-4340-ja",
            "kind": "manufacturer-manual-ja",
            "url": "https://damiao.enactic.ai/products/hardware/dm-j4340-2ec-v1.0/",
            "sha256": "cde66efa865650033446f86eb7bc1b60a80cb7368be7cdfc75195c92fd741dcf",
            "bytes": 41831,
            "excerpt": "DM-J4340-2EC 定格トルク 9NM ピークトルク 27NM",
        },
        {
            "id": "src-damiao-4340p-base-zh",
            "kind": "manufacturer-page-zh-dated",
            "url": "https://www.damiaokeji.com/index.php?c=show&id=101",
            "sha256": "0579df038ebbdaab99fb7d957f9c8270797ff9b897b55cc9d9d4cce7115eef22",
            "bytes": 21144,
            "excerpt": "DM-J4340P-2EC 额定扭矩：9Nm 峰值扭矩：27Nm",
            "receipt": "dated local capture, not a live certificate",
        },
        {
            "id": "src-damiao-4340-base-zh",
            "kind": "manufacturer-page-zh-dated",
            "url": "https://www.damiaokeji.com/index.php?c=show&id=100",
            "sha256": "28d279438b7eba1a9866d647b34222afe6fac28e7f63f62a3b0a337e28d12a56",
            "bytes": 20834,
            "excerpt": "DM-J4340-2EC 额定扭矩：9Nm 峰值扭矩：27Nm",
            "receipt": "dated local capture, not a live certificate",
        },
        {
            "id": "src-damiao-4340p-v11-zh",
            "kind": "manufacturer-page-zh-dated",
            "url": "https://www.damiaokeji.com/index.php?c=show&id=134",
            "sha256": "2e64aeed7d0f15f043ce8481e43a958212913deae549a8191ccb06925b6f40d4",
            "bytes": 21109,
            "excerpt": "DM-J4340P-2EC V1.1 额定扭矩：12Nm 峰值扭矩：40Nm",
            "receipt": "dated local capture, not a live certificate",
        },
        {
            "id": "src-damiao-4340-v11-zh",
            "kind": "manufacturer-page-zh-dated",
            "url": "https://www.damiaokeji.com/index.php?c=show&id=135",
            "sha256": "14cb369b8869e442f450c4453ace37e819b3a0f5557bf937b5756662db8258d5",
            "bytes": 20519,
            "excerpt": "DM-J4340-2EC V1.1 额定扭矩：12Nm 峰值扭矩：40Nm",
            "receipt": "dated local capture, not a live certificate",
        },
        {
            "id": "src-gsxt",
            "kind": "registry-entrypoint",
            "url": "https://www.gsxt.gov.cn/",
            "sha256": "1d154db7269577531edde9fc674303ff6fdf0c43d839caad509e2081831db60f",
            "bytes": 921,
            "excerpt": "HTTP 521. No company record returned.",
            "receipt": "dated local capture, not a live certificate",
            "status": 521,
        },
    ]
    claims = [
        {
            "id": "claim-so101-leader-qty",
            "kind": "project_parts",
            "status": "quoted_from_project_list",
            "text": "SO-101 leader list calls for 2x C044 7.4V 1/191 and 3x C046 7.4V 1/147.",
            "source_ids": ["src-soarm-readme", "src-soarm-issue-161"],
            "physical_inspection": False,
            "source_legitimacy": False,
        },
        {
            "id": "claim-c046-sheet-conflict",
            "kind": "catalog_torque_label",
            "status": "quoted_conflict",
            "text": "Akizuki C046 PDF cover gear 1:191 disagrees with table 1/147. Seeed C046 PDF agrees on 1:147. C044 sheets agree on 1:191.",
            "source_ids": [
                "src-c044-akizuki-pdf",
                "src-c046-akizuki-pdf",
                "src-c046-seeed-pdf",
                "src-c044-seeed-pdf",
            ],
            "physical_inspection": False,
            "source_legitimacy": False,
        },
        {
            "id": "claim-openarm-j3",
            "kind": "bom_line",
            "status": "quoted_from_published_bom",
            "text": "OpenArm 2.0 BOM lists J3 motor DM-J4340P-2EC quantity 2. BOM line does not name a V1.1 revision.",
            "source_ids": ["src-openarm-bom-csv"],
            "sku": "DM-J4340P-2EC",
            "joint": "J3",
            "qty": 2,
            "revision_on_bom": None,
            "physical_inspection": False,
            "source_legitimacy": False,
        },
        {
            "id": "claim-openarm-j4",
            "kind": "bom_line",
            "status": "quoted_from_published_bom",
            "text": "OpenArm 2.0 BOM lists J4 motor DM-J4340-2EC quantity 2. BOM line does not name a V1.1 revision.",
            "source_ids": ["src-openarm-bom-csv"],
            "sku": "DM-J4340-2EC",
            "joint": "J4",
            "qty": 2,
            "revision_on_bom": None,
            "physical_inspection": False,
            "source_legitimacy": False,
        },
        {
            "id": "claim-torque-4340p-base",
            "kind": "catalog_torque_label",
            "status": "quoted_catalog_label",
            "text": "Base or V1.0 labels for DM-J4340P-2EC quote 9 Nm rated and 27 Nm peak.",
            "source_ids": [
                "src-damiao-4340p-en",
                "src-damiao-4340p-ja",
                "src-damiao-4340p-base-zh",
                "src-openarm-motor-en",
            ],
            "sku": "DM-J4340P-2EC",
            "revision_label": "base-or-v1.0",
            "rated_nm": 9,
            "peak_nm": 27,
            "physical_inspection": False,
            "source_legitimacy": False,
        },
        {
            "id": "claim-torque-4340-base",
            "kind": "catalog_torque_label",
            "status": "quoted_catalog_label",
            "text": "Base or V1.0 labels for DM-J4340-2EC quote 9 Nm rated and 27 Nm peak.",
            "source_ids": [
                "src-damiao-4340-en",
                "src-damiao-4340-ja",
                "src-damiao-4340-base-zh",
                "src-openarm-motor-en",
            ],
            "sku": "DM-J4340-2EC",
            "revision_label": "base-or-v1.0",
            "rated_nm": 9,
            "peak_nm": 27,
            "physical_inspection": False,
            "source_legitimacy": False,
        },
        {
            "id": "claim-torque-4340p-v11",
            "kind": "catalog_torque_label",
            "status": "quoted_catalog_label",
            "text": "Dated V1.1 page capture for DM-J4340P-2EC quotes 12 Nm rated and 40 Nm peak. Dated English V1.0 page captures do not show those V1.1 figures.",
            "source_ids": ["src-damiao-4340p-v11-zh"],
            "sku": "DM-J4340P-2EC",
            "revision_label": "V1.1",
            "rated_nm": 12,
            "peak_nm": 40,
            "physical_inspection": False,
            "source_legitimacy": False,
        },
        {
            "id": "claim-torque-4340-v11",
            "kind": "catalog_torque_label",
            "status": "quoted_catalog_label",
            "text": "Dated V1.1 page capture for DM-J4340-2EC quotes 12 Nm rated and 40 Nm peak. Dated English V1.0 page captures do not show those V1.1 figures.",
            "source_ids": ["src-damiao-4340-v11-zh"],
            "sku": "DM-J4340-2EC",
            "revision_label": "V1.1",
            "rated_nm": 12,
            "peak_nm": 40,
            "physical_inspection": False,
            "source_legitimacy": False,
        },
        {
            "id": "claim-gsxt",
            "kind": "gsxt_registration",
            "status": "absent",
            "text": "GSXT entry returned HTTP 521. No company record. Registration is unverified.",
            "source_ids": ["src-gsxt"],
            "http_status": 521,
            "verified": False,
            "physical_inspection": False,
            "source_legitimacy": False,
        },
        {
            "id": "claim-physical-lot",
            "kind": "physical_lot_measurement",
            "status": "unavailable",
            "text": "No physical lot measurement is available. Catalog labels are not a lot test.",
            "source_ids": [],
            "physical_inspection": False,
            "source_legitimacy": False,
        },
        {
            "id": "claim-dossier-signature",
            "kind": "dossier_issuer_signature",
            "status": "unsigned_specimen",
            "text": "A dossier issuer signature, if later applied, is distinct from the manufacturer and does not prove factory identity, GSXT registration, or a physical measurement.",
            "source_ids": [],
            "physical_inspection": False,
            "source_legitimacy": False,
        },
    ]
    return {
        "schema": SCHEMA,
        "marking": MARKING_SPECIMEN,
        "issuer": {
            "id": "TEST-DOSSIER-ISSUER",
            "kid": "TEST-KID-SPECIMEN",
            "role": "dossier-issuer",
            "note": "Distinct from Damiao, Feetech, OpenArm, and any registry.",
        },
        "issued_at": "2026-12-26T20:37:05Z",
        "sources": sources,
        "claims": claims,
        "limits": {
            "factory_verification": False,
            "gsxt_registration": False,
            "physical_lot_measurement": False,
            "condition_testing": False,
            "suitability": False,
            "acceptance": False,
            "physical_access": False,
            "signature_increments_physical_inspection": False,
            "signature_increments_source_legitimacy": False,
        },
    }


def _check(cid: str, ok: bool, message: str) -> dict:
    return {"id": cid, "ok": bool(ok), "message": message}


def _index_pins(rows: Any) -> dict[str, dict]:
    out: dict[str, dict] = {}
    if not isinstance(rows, list):
        return out
    for row in rows:
        if isinstance(row, dict) and isinstance(row.get("url"), str):
            out[row["url"]] = row
        if isinstance(row, dict) and isinstance(row.get("id"), str):
            out[row["id"]] = row
    return out


def _select_trusted(trusted_keys: Any, kid: Any, issuer_id: Any) -> tuple[dict | None, list[dict]]:
    checks: list[dict] = []
    if not isinstance(trusted_keys, list) or not trusted_keys:
        checks.append(_check("trusted_keys", False, "caller must pin at least one trusted public key"))
        return None, checks
    matches = []
    for i, row in enumerate(trusted_keys):
        if not isinstance(row, dict):
            checks.append(_check(f"trusted_keys[{i}]", False, "trusted key row must be an object"))
            continue
        if row.get("private_key_b64") or row.get("d") or row.get("private_key"):
            checks.append(_check(f"trusted_keys[{i}]", False, "trusted pin must not carry private key material"))
            continue
        raw_b64 = row.get("public_key_b64")
        if not isinstance(raw_b64, str):
            checks.append(_check(f"trusted_keys[{i}]", False, "public_key_b64 is required"))
            continue
        try:
            raw = _unb64(raw_b64)
            public_key_from_raw(raw)
        except Exception:
            checks.append(_check(f"trusted_keys[{i}]", False, "public_key_b64 is not a 32-byte Ed25519 key"))
            continue
        kid_ok = (kid is None) or (row.get("kid") == kid)
        issuer_ok = (issuer_id is None) or (row.get("issuer_id") == issuer_id)
        if kid_ok and issuer_ok:
            matches.append(row)
    if not matches:
        checks.append(
            _check(
                "issuer_pin",
                False,
                "unknown verifier or new issuer: kid/issuer_id is not in the caller-pinned trusted keys",
            )
        )
        return None, checks
    if len(matches) > 1:
        checks.append(_check("issuer_pin", False, "trusted pins are ambiguous for this kid and issuer"))
        return None, checks
    checks.append(_check("issuer_pin", True, "kid and issuer_id match a caller-pinned trusted key"))
    return matches[0], checks


def verify_envelope(payload: dict) -> dict:
    checks: list[dict] = []
    envelope = payload.get("envelope")
    trusted_keys = payload.get("trusted_keys")
    fresh_pins = payload.get("fresh_pins")
    prior_manifest = payload.get("prior_manifest")

    if not isinstance(envelope, dict):
        return _result(False, "fail", [_check("envelope", False, "envelope must be an object")], None)

    # Submitted keys inside the envelope are not a trust root.
    if envelope.get("public_key_b64") or envelope.get("jwks") or envelope.get("trusted_keys"):
        checks.append(
            _check(
                "submitted_keys_ignored",
                True,
                "keys submitted with the report are ignored; only caller-pinned trusted_keys are used",
            )
        )

    manifest = envelope.get("manifest")
    if not isinstance(manifest, dict):
        checks.append(_check("manifest", False, "envelope.manifest must be an object"))
        return _result(False, "fail", checks, None)

    try:
        normalized = normalize_manifest(manifest)
        message = canonical_bytes(normalized)
        digest = sha256_hex(message)
    except Exception as exc:
        checks.append(_check("canonical", False, "manifest is not canonicalizable: " + str(exc)))
        return _result(False, "fail", checks, None)

    checks.append(_check("schema", normalized.get("schema") == SCHEMA, "manifest schema " + SCHEMA))
    claimed_digest = envelope.get("manifest_sha256")
    checks.append(
        _check(
            "manifest_sha256",
            claimed_digest == digest,
            "manifest_sha256 matches canonical bytes" if claimed_digest == digest else "manifest_sha256 does not match canonical bytes",
        )
    )
    checks.append(_check("alg", envelope.get("alg") == ALG, "alg Ed25519"))

    kid = envelope.get("kid") or (normalized.get("issuer") or {}).get("kid")
    issuer_id = envelope.get("issuer_id") or (normalized.get("issuer") or {}).get("id")
    pin, pin_checks = _select_trusted(trusted_keys, kid, issuer_id)
    checks.extend(pin_checks)

    sig_ok = False
    if pin is None:
        checks.append(_check("signature", False, "signature not checked: no matching caller-pinned key"))
    else:
        try:
            signature = _unb64(str(envelope.get("signature_b64", "")))
            if len(signature) != 64:
                raise ValueError("signature must be 64 bytes")
            public_key_from_raw(_unb64(pin["public_key_b64"])).verify(signature, message)
            sig_ok = True
            checks.append(_check("signature", True, "Ed25519 signature valid over canonical manifest bytes"))
        except (InvalidSignature, ValueError, KeyError):
            checks.append(_check("signature", False, "Ed25519 signature invalid or malformed"))

    source_changes = []
    claim_changes = []
    freshness = "unchecked"
    if isinstance(fresh_pins, list):
        freshness = "checked"
        pin_index = _index_pins(fresh_pins)
        for src in normalized.get("sources") or []:
            if not isinstance(src, dict):
                continue
            current = pin_index.get(src.get("url")) or pin_index.get(src.get("id"))
            if current is None:
                source_changes.append(
                    {"id": src.get("id"), "url": src.get("url"), "status": "unknown_or_missing_fresh_pin"}
                )
            elif current.get("sha256") != src.get("sha256"):
                source_changes.append(
                    {
                        "id": src.get("id"),
                        "url": src.get("url"),
                        "status": "changed",
                        "report_sha256": src.get("sha256"),
                        "fresh_sha256": current.get("sha256"),
                    }
                )
        if source_changes:
            checks.append(_check("fresh_pins", False, "one or more report sources changed or lack a fresh pin"))
        else:
            checks.append(_check("fresh_pins", True, "fresh pins match every report source digest"))
    else:
        checks.append(_check("fresh_pins", True, "fresh pins not supplied; source freshness unchecked"))

    if isinstance(prior_manifest, dict):
        try:
            prior = normalize_manifest(prior_manifest)
            prior_claims = {c.get("id"): c for c in prior.get("claims") or [] if isinstance(c, dict)}
            now_claims = {c.get("id"): c for c in normalized.get("claims") or [] if isinstance(c, dict)}
            for cid, claim in now_claims.items():
                old = prior_claims.get(cid)
                if old is None:
                    claim_changes.append({"id": cid, "status": "added"})
                elif canonical_bytes(old) != canonical_bytes(claim):
                    claim_changes.append({"id": cid, "status": "changed"})
            for cid in prior_claims:
                if cid not in now_claims:
                    claim_changes.append({"id": cid, "status": "removed"})
            if claim_changes:
                checks.append(_check("claim_diff", False, "one or more claims changed relative to prior_manifest"))
            else:
                checks.append(_check("claim_diff", True, "claims match prior_manifest"))
        except Exception as exc:
            checks.append(_check("claim_diff", False, "prior_manifest could not be compared: " + str(exc)))

    limits = normalized.get("limits") if isinstance(normalized.get("limits"), dict) else {}
    # A valid local signature never upgrades inspection. Self-asserted limits
    # are not a physical lot test, GSXT registration, or factory verification.
    inspection = {
        "physical_lot_measurement": False,
        "gsxt_registration": False,
        "factory_verification": False,
        "source_legitimacy": False,
        "signature_increments_physical_inspection": False,
        "signature_increments_source_legitimacy": False,
    }
    claimed_inspection = bool(
        limits.get("physical_lot_measurement")
        or limits.get("gsxt_registration")
        or limits.get("factory_verification")
        or limits.get("source_legitimacy")
    )
    if claimed_inspection:
        checks.append(
            _check(
                "limits_not_inspection",
                False,
                "manifest limits claim inspection this verifier cannot confirm",
            )
        )
    else:
        checks.append(
            _check(
                "limits_not_inspection",
                True,
                "manifest limits do not claim physical, registry, or factory inspection",
            )
        )

    bind = payload.get("bind")
    bind_ok = True
    if bind is not None:
        if not isinstance(bind, dict) or not isinstance(bind.get("claim_id"), str) or not isinstance(bind.get("sku"), str):
            checks.append(_check("bind", False, "bind needs claim_id and sku"))
            bind_ok = False
        else:
            claims = {
                c.get("id"): c
                for c in (normalized.get("claims") or [])
                if isinstance(c, dict)
            }
            claim = claims.get(bind["claim_id"])
            if not isinstance(claim, dict) or claim.get("sku") != bind["sku"]:
                checks.append(_check("bind", False, "bound claim sku does not match the requested sku"))
                bind_ok = False
            else:
                checks.append(_check("bind", True, "bound claim sku matches the requested sku"))

    crypto_ok = all(
        c["ok"]
        for c in checks
        if c["id"] in {"schema", "manifest_sha256", "alg", "issuer_pin", "signature", "trusted_keys"}
        or c["id"].startswith("trusted_keys")
    ) and sig_ok and pin is not None

    if not crypto_ok or not bind_ok or claimed_inspection:
        verdict = "fail"
        ok = False
    elif source_changes or claim_changes:
        verdict = "changed"
        ok = False
    elif freshness == "unchecked":
        verdict = "pass_signature_only"
        ok = True
    else:
        verdict = "pass"
        ok = True

    return {
        "ok": ok,
        "verdict": verdict,
        "schema": SCHEMA,
        "manifest_sha256": digest,
        "issuer_id": issuer_id,
        "kid": kid,
        "freshness": freshness,
        "source_changes": source_changes,
        "claim_changes": claim_changes,
        "inspection": inspection,
        "limits": {
            "factory_verification": False,
            "physical_access": False,
            "live_read": False,
        },
        "checks": checks,
        "marking": normalized.get("marking"),
    }


def _result(ok: bool, verdict: str, checks: list[dict], digest: str | None) -> dict:
    return {
        "ok": ok,
        "verdict": verdict,
        "schema": SCHEMA,
        "manifest_sha256": digest,
        "checks": checks,
        "inspection": {
            "physical_lot_measurement": False,
            "gsxt_registration": False,
            "factory_verification": False,
            "source_legitimacy": False,
            "signature_increments_physical_inspection": False,
            "signature_increments_source_legitimacy": False,
        },
    }


def self_test() -> dict:
    """Pinned-signature check on ephemeral synthetic TEST keys. Not a certificate."""
    key = Ed25519PrivateKey.generate()
    priv = key.private_bytes_raw()
    pub = key.public_key().public_bytes_raw()
    manifest = specimen()
    manifest["marking"] = MARKING_TEST
    manifest["issuer"] = {
        "id": "TEST-ISSUER-SELF",
        "kid": "TEST-KID-SELF",
        "role": "dossier-issuer",
    }
    envelope = sign_canonical(manifest, priv)
    trusted = [
        {
            "kid": "TEST-KID-SELF",
            "issuer_id": "TEST-ISSUER-SELF",
            "public_key_b64": _b64(pub),
        }
    ]
    gold = verify_envelope({"envelope": envelope, "trusted_keys": trusted})
    other = Ed25519PrivateKey.generate()
    swapped = verify_envelope(
        {
            "envelope": envelope,
            "trusted_keys": [
                {
                    "kid": "TEST-KID-SELF",
                    "issuer_id": "TEST-ISSUER-SELF",
                    "public_key_b64": _b64(other.public_key().public_bytes_raw()),
                }
            ],
        }
    )
    gold_ok = bool(gold.get("ok")) and gold.get("verdict") in {"pass", "pass_signature_only"}
    negative_ok = (not bool(swapped.get("ok"))) and swapped.get("verdict") == "fail"
    return {
        "ok": gold_ok and negative_ok,
        "operation": "self-test",
        "synthetic": True,
        "marking": MARKING_TEST,
        "pinned_signature": "pass" if gold_ok else "fail",
        "negative_control": "fail" if negative_ok else "unexpected",
        "manifest_sha256": envelope.get("manifest_sha256"),
        "note": "Ephemeral synthetic TEST keys generated in memory. Not a certificate, registration, lab result, or live organization signature.",
    }


def handle(operation: str, payload: dict) -> dict:
    if not isinstance(payload, dict):
        return {"ok": False, "verdict": "fail", "error": "payload must be an object"}
    if operation == "sample":
        manifest = specimen()
        return {
            "ok": True,
            "operation": "sample",
            "manifest": manifest,
            "manifest_sha256": digest_manifest(manifest),
            "canonical_utf8_sha256": digest_manifest(manifest),
            "note": "Unsigned public specimen. Source hashes are dated examples, not a live OEM certificate. Verify needs caller-pinned trusted keys. This kit does not sign as a live organization.",
        }
    if operation == "verify":
        # Local-only. No network.
        return verify_envelope(payload)
    if operation == "self-test":
        return self_test()
    return {"ok": False, "verdict": "fail", "error": "unsupported operation", "supported": ["sample", "verify", "self-test"]}


def _cli(argv: list[str]) -> int:
    import sys
    from pathlib import Path

    if len(argv) < 2 or argv[1] in {"-h", "--help"}:
        sys.stdout.write(
            "metrology_seal.py sample|verify|digest|self-test\n"
            "verify ENVELOPE.json --trusted PINS.json [--fresh PINS.json] [--prior MANIFEST.json] [--bind-claim ID --bind-sku SKU]\n"
            "self-test runs a pinned signature and a negative control on ephemeral synthetic TEST keys\n"
        )
        return 0
    try:
        return _cli_dispatch(argv)
    except Exception:
        sys.stderr.write("The request was refused.\n")
        return 2


def _cli_dispatch(argv: list[str]) -> int:
    import sys
    from pathlib import Path

    cmd = argv[1]
    if cmd == "sample":
        json.dump(handle("sample", {}), sys.stdout, indent=2, sort_keys=True)
        sys.stdout.write("\n")
        return 0
    if cmd == "self-test":
        result = self_test()
        json.dump(result, sys.stdout, indent=2, sort_keys=True)
        sys.stdout.write("\n")
        return 0 if result.get("ok") else 1
    if cmd == "digest":
        if len(argv) < 3:
            sys.stderr.write("digest needs a manifest JSON file\n")
            return 2
        manifest = json.loads(Path(argv[2]).read_text(encoding="utf-8"))
        if "manifest" in manifest and isinstance(manifest["manifest"], dict):
            manifest = manifest["manifest"]
        json.dump({"ok": True, "manifest_sha256": digest_manifest(manifest)}, sys.stdout, indent=2, sort_keys=True)
        sys.stdout.write("\n")
        return 0
    if cmd == "verify":
        if len(argv) < 3:
            sys.stderr.write("verify needs an envelope JSON file\n")
            return 2
        flags: dict[str, str] = {}
        i = 3
        while i < len(argv):
            if argv[i] in {"--trusted", "--fresh", "--prior", "--bind-claim", "--bind-sku"} and i + 1 < len(argv):
                flags[argv[i][2:].replace("-", "_")] = argv[i + 1]
                i += 2
                continue
            sys.stderr.write("unknown verify argument\n")
            return 2
        envelope_path = Path(argv[2])
        if not envelope_path.is_file():
            sys.stderr.write("verify needs an existing envelope JSON file\n")
            return 2
        trusted_path = Path(flags["trusted"]) if flags.get("trusted") else None
        if trusted_path is not None and not trusted_path.is_file():
            sys.stderr.write("verify needs an existing trusted pins JSON file\n")
            return 2
        envelope = json.loads(envelope_path.read_text(encoding="utf-8"))
        if "envelope" in envelope and isinstance(envelope["envelope"], dict) and "manifest" not in envelope:
            envelope = envelope["envelope"]
        payload: dict[str, Any] = {"envelope": envelope, "trusted_keys": []}
        if trusted_path is not None:
            payload["trusted_keys"] = json.loads(trusted_path.read_text(encoding="utf-8"))
        if flags.get("fresh"):
            payload["fresh_pins"] = json.loads(Path(flags["fresh"]).read_text(encoding="utf-8"))
        if flags.get("prior"):
            prior = json.loads(Path(flags["prior"]).read_text(encoding="utf-8"))
            payload["prior_manifest"] = prior.get("manifest", prior)
        if flags.get("bind_claim") or flags.get("bind_sku"):
            payload["bind"] = {"claim_id": flags.get("bind_claim"), "sku": flags.get("bind_sku")}
        result = handle("verify", payload)
        json.dump(result, sys.stdout, indent=2, sort_keys=True)
        sys.stdout.write("\n")
        return 0 if result.get("ok") else 1
    sys.stderr.write("unknown command\n")
    return 2


if __name__ == "__main__":
    import sys

    raise SystemExit(_cli(sys.argv))
