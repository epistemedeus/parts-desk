#!/usr/bin/env python3
"""Local public examples. These are demonstrations, not live supplier matches."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATASET = HERE / "dataset.json"


def digest_check() -> dict:
    raw = DATASET.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    data = json.loads(raw.decode("utf-8"))
    return {
        "example": True,
        "label": "EXAMPLE digest check of the public dataset file",
        "file": "dataset.json",
        "sha256": digest,
        "dated": data.get("dated"),
        "part_ids": sorted((data.get("parts") or {}).keys()),
    }


def wrong_variant_example() -> dict:
    buyer_sku = "ST-3215-C044"
    offered_sku = "ST-3215-C046"
    outcome = "match" if buyer_sku == offered_sku else "mismatch"
    return {
        "example": True,
        "label": "EXAMPLE wrong-variant identity check using public SKUs only",
        "buyer_sku": buyer_sku,
        "offered_sku": offered_sku,
        "outcome": outcome,
        "reason": "identity",
        "note": "C044 and C046 are different public suffixes. This local example does not use prices, stock, or private records.",
    }


def main() -> None:
    print(json.dumps({"digest_check": digest_check(), "wrong_variant": wrong_variant_example()}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
