#!/usr/bin/env python3
"""Build a single Cloudflare ES module from the public dataset and catalog.py."""

from __future__ import annotations

import hashlib
import json
import os
import shlex
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from pack_kit import RELEASE_SHA256, archive
from catalog import (  # noqa: E402
    catalog_record,
    dataset_sha256,
    invalid_input,
    load_dataset,
    part_record,
    unknown_part,
    unsupported_input,
)

EXPECTED_DATASET = "fbfdf895a066ca29e836274a2a9bf289b53b6cbcbf3ba94bd307b0819b566ad6"
SRC = HERE / "worker.src.js"
OUT = HERE / "worker.js"
DATA = HERE / "dataset.json"

# Build-time inputs. Override with PARTS_KIT_REPO and PARTS_KIT_RELEASE_SHA256.
KIT_REPO = os.environ.get("PARTS_KIT_REPO", "https://github.com/epistemedeus/parts-desk")
KIT_URL = "https://github.com/epistemedeus/parts-desk/releases/download/parts-kit-v1.0.0/parts-kit.zip"
KIT_IMAGE = "https://neomorphic.io/favicon.svg"
KIT_NANDA = (
    "https://api.nandaindex.org/api/v1/resolve?locator=urn%3Aair%3Aneomorphic.io%3Aagent%3Aneomorphic"
)
REGISTRATION_TYPE = "https://eips.ethereum.org/EIPS/eip-8004#registration-v1"


def alias_map(data: dict) -> dict[str, str]:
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


def offers_record() -> dict:
    return {
        "ok": True,
        "name": "Parts Desk by Neomorphic",
        "quote_requests": "contact@neomorphic.io",
        "offers": [
            {
                "id": "supplier-record-comparison",
                "usd": "199",
                "summary": "Factory and specification dossier with supplier records, cited data sheets, differences to confirm and a ready-to-send request for quotation.",
            },
            {
                "id": "scoped-bom-rfq",
                "usd": "750 to 1500",
                "summary": "Bill of materials, English and Chinese quotation requests and URDF or MJCF simulator files from agreed geometry.",
            },
            {
                "id": "supplier-export-kit",
                "usd": "1500 to 2500",
                "summary": "Factory export kit with English part records, MCP tools, an A2A card, llms.txt and simulator files from agreed geometry.",
            },
        ],
        "note": "Send the part code, intended use and desired output for a written quote. Public part checks are free.",
    }


def kit_record() -> dict:
    payload = archive()
    size = len(payload)
    digest = hashlib.sha256(payload).hexdigest()
    fetch = f"""import hashlib, io, os, urllib.request, zipfile
if os.listdir():
    raise SystemExit("Start in an empty directory")
with urllib.request.urlopen("{KIT_URL}", timeout=60) as response:
    data = response.read({size + 1})
if len(data) != {size} or hashlib.sha256(data).hexdigest() != "{digest}":
    raise SystemExit("Kit download failed verification")
with zipfile.ZipFile(io.BytesIO(data)) as kit:
    if hashlib.sha256(kit.read("offline/release.json")).hexdigest() != "{RELEASE_SHA256}":
        raise SystemExit("Kit manifest failed verification")
    os.mkdir("offline")
    kit.extractall()"""
    return {
        "ok": True,
        "skill": "Get the parts kit",
        "invoke": "Get the parts kit",
        "selector": {"operation": "kit"},
        "repo": KIT_REPO,
        "release_file": "offline/release.json",
        "release_sha256": RELEASE_SHA256,
        "download_url": KIT_URL,
        "archive_bytes": size,
        "archive_sha256": digest,
        "setup": "In an empty directory with Python 3.12 and venv, run the first command in a POSIX shell for the sample. The remaining checks are optional.",
        "python": "3.12",
        "commands": [
            f"python3.12 -I -c {shlex.quote(fetch)} &&\n"
            "python3.12 -I -m venv .venv &&\n"
            ".venv/bin/python3 -m pip install -r offline/requirements.txt &&\n"
            ".venv/bin/python3 offline/client.py sample",
            ".venv/bin/python3 offline/client.py run --input offline/sample.json",
            ".venv/bin/python3 offline/metrology_seal.py sample",
            ".venv/bin/python3 offline/metrology_seal.py self-test",
        ],
        "sample": {
            "ok": True,
            "feasible": True,
            "optimal": True,
            "status": "optimal",
            "schema": "parts-offer-kit.v1",
            "supplier_count": 1,
            "line_count": 2,
            "rejected_offer_count": 6,
            "held_line_count": 0,
            "within_budget": True,
            "question": "Review the local plan. No order is released until book-keeping and supplier consent.",
            "note": "Fictional sample. Not a quote, stock record, or certificate.",
        },
        "quote_requests": "contact@neomorphic.io",
        "quote_usd": "199",
        "local_only": True,
        "note": "Keep the parts list and offers on the machine that runs the kit. Share only a later mutual-consent result.",
    }


def render() -> bytes:
    raw = DATA.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != EXPECTED_DATASET or digest != dataset_sha256():
        raise SystemExit(f"dataset hash mismatch: {digest}")
    data = load_dataset()
    cache = {
        "dataset_sha256": digest,
        "dated": data.get("dated"),
        "examples": list(data.get("examples") or []),
        "aliases": alias_map(data),
        "catalogs": {
            "so101": catalog_record("so101"),
            "openarm": catalog_record("openarm"),
        },
        "parts": {part_id: part_record(part_id) for part_id in (data.get("parts") or {})},
        "unknown": unknown_part(),
        "invalid": invalid_input(),
        "unsupported": unsupported_input(),
        "offers": offers_record(),
        "kit": kit_record(),
        "image": KIT_IMAGE,
        "nanda": KIT_NANDA,
        "registration_type": REGISTRATION_TYPE,
    }
    src = SRC.read_text(encoding="utf-8")
    blob = json.dumps(cache, ensure_ascii=False, separators=(",", ":"))
    if "/*__CACHE__*/" not in src:
        raise SystemExit("worker.src.js is missing the cache placeholder")
    out = src.replace("/*__CACHE__*/", blob)
    return out.encode("utf-8")


def main() -> None:
    OUT.write_bytes(render())
    release = HERE / "release.json"
    record = json.loads(release.read_bytes())
    for row in record["public_files"]:
        data = (HERE / row["file"]).read_bytes()
        row.update(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    release.write_bytes((json.dumps(record, indent=2) + "\n").encode())
    print(f"wrote {OUT} bytes={OUT.stat().st_size} sha256={hashlib.sha256(OUT.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()
