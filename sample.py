#!/usr/bin/env python3
"""Signed-out Parts Desk client using stock A2A SDK and MCP packages.

Prime from the public origin, the agent card, and llms.txt. Then read SO101,
ST-3215-C046, and both OpenArm suffixes. Internal QA headers stay off unless
--internal-qa is set.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import sys
from typing import Any
from urllib.parse import urlparse

import httpx
from a2a.client import A2ACardResolver, ClientConfig, create_client
from a2a.client.card_resolver import parse_agent_card
from a2a.helpers import new_text_message
from a2a.types import Role, SendMessageRequest
from google.protobuf.json_format import MessageToDict
from mcp.client.client import Client
from mcp.client.streamable_http import streamable_http_client
from mcp.shared._httpx_utils import create_mcp_http_client

DEFAULT_ORIGIN = "https://parts-desk.epistemedeus.workers.dev"
QA_HEADERS = {
    "User-Agent": "Pilot-Internal-QA/1.0",
    "X-Pilot-Traffic": "internal-qa",
}
SO101_TEXT = "SO101"
NEGATIVE_TEXT = "NOT-A-PUBLIC-PART"
C046 = "ST-3215-C046"
OPENARM_P = "DM-J4340P-2EC"
OPENARM = "DM-J4340-2EC"
REQUEST_CAP = 30


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def client_headers(internal_qa: bool) -> dict[str, str]:
    return dict(QA_HEADERS) if internal_qa else {}


class RequestLog:
    def __init__(self, host: str, internal_qa: bool) -> None:
        self.host = host
        self.internal_qa = internal_qa
        self.rows: list[dict[str, Any]] = []

    def record(self, request: Any, response: Any) -> None:
        url = str(request.url)
        parsed = urlparse(url)
        if parsed.hostname != self.host:
            return
        body = b""
        digest = None
        nbytes = None
        consumed = getattr(response, "is_stream_consumed", True)
        if consumed:
            try:
                body = response.content
                digest = sha256_bytes(body)
                nbytes = len(body)
            except Exception:
                digest = None
                nbytes = None
        headers = {k.lower(): v for k, v in request.headers.items()}
        self.rows.append(
            {
                "method": request.method,
                "path": parsed.path,
                "status": response.status_code,
                "bytes": nbytes,
                "sha256": digest,
                "streaming": not consumed,
                "qa_user_agent": headers.get("user-agent") == QA_HEADERS["User-Agent"],
                "qa_traffic": headers.get("x-pilot-traffic") == QA_HEADERS["X-Pilot-Traffic"],
            }
        )
        journal = os.environ.get("REQUEST_JOURNAL")
        if journal:
            with open(journal, "a", encoding="utf-8") as handle:
                handle.write(json.dumps(self.rows[-1], ensure_ascii=False) + "\n")
        if len(self.rows) > REQUEST_CAP:
            raise RuntimeError(f"request cap {REQUEST_CAP} exceeded")


def install_request_log(log: RequestLog) -> None:
    orig_sync = httpx.Client.send
    orig_async = httpx.AsyncClient.send

    def sync_send(self, request, *args, **kwargs):  # type: ignore[no-untyped-def]
        response = orig_sync(self, request, *args, **kwargs)
        log.record(request, response)
        return response

    async def async_send(self, request, *args, **kwargs):  # type: ignore[no-untyped-def]
        response = await orig_async(self, request, *args, **kwargs)
        log.record(request, response)
        return response

    httpx.Client.send = sync_send  # type: ignore[method-assign]
    httpx.AsyncClient.send = async_send  # type: ignore[method-assign]

    try:
        import httpx2
    except ImportError:
        return

    orig_sync2 = httpx2.Client.send
    orig_async2 = httpx2.AsyncClient.send

    def sync_send2(self, request, *args, **kwargs):  # type: ignore[no-untyped-def]
        response = orig_sync2(self, request, *args, **kwargs)
        log.record(request, response)
        return response

    async def async_send2(self, request, *args, **kwargs):  # type: ignore[no-untyped-def]
        response = await orig_async2(self, request, *args, **kwargs)
        log.record(request, response)
        return response

    httpx2.Client.send = sync_send2  # type: ignore[method-assign]
    httpx2.AsyncClient.send = async_send2  # type: ignore[method-assign]


def bilingual_ok(record: dict[str, Any]) -> bool:
    question = record.get("question") or {}
    return bool(isinstance(question, dict) and question.get("en") and question.get("zh"))


def compact_record(record: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {
        "ok": record.get("ok"),
        "error": record.get("error"),
        "catalog": record.get("catalog"),
        "part_id": record.get("part_id"),
        "sku": record.get("sku"),
        "decision": record.get("decision"),
        "question_en": (record.get("question") or {}).get("en") if isinstance(record.get("question"), dict) else None,
        "question_zh": (record.get("question") or {}).get("zh") if isinstance(record.get("question"), dict) else None,
    }
    if record.get("parts"):
        out["part_ids"] = [part.get("part_id") for part in record["parts"]]
        out["skus"] = [part.get("sku") for part in record["parts"]]
    if record.get("examples"):
        out["examples"] = record.get("examples")
    ratio = record.get("ratio")
    if isinstance(ratio, dict):
        out["ratio_status"] = ratio.get("status")
    return {key: value for key, value in out.items() if value is not None}


def parse_llms_prices(text: str) -> list[str]:
    prices = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("- USD "):
            prices.append(stripped[2:])
    return prices


def _text_from_sdk(result: object) -> dict[str, Any]:
    payload = MessageToDict(result, preserving_proto_field_name=False)
    if payload.get("message"):
        parts = payload["message"].get("parts") or []
    else:
        task = payload.get("task") or payload
        artifacts = task.get("artifacts") or []
        parts = (artifacts[0].get("parts") or []) if artifacts else (task.get("parts") or [])
    for part in parts:
        data = part.get("data")
        if isinstance(data, dict):
            return data
        if "text" in part:
            parsed = json.loads(part["text"])
            if isinstance(parsed, dict):
                return parsed
    raise RuntimeError(f"A2A response had no object part: {payload}")


def _mcp_object(result: object) -> dict[str, Any]:
    structured = getattr(result, "structured_content", None)
    if isinstance(structured, dict):
        if "result" in structured and len(structured) == 1 and isinstance(structured["result"], dict):
            return structured["result"]
        return structured
    for item in getattr(result, "content", []) or []:
        text = getattr(item, "text", None)
        if text:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                return parsed
    raise RuntimeError(f"MCP tool returned no object: {result}")


async def a2a_session(origin: str, texts: list[str], headers: dict[str, str]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    async with httpx.AsyncClient(headers=headers, timeout=20.0, verify=True) as httpx_client:
        resolver = A2ACardResolver(httpx_client=httpx_client, base_url=origin)
        card = await resolver.get_agent_card()
        client = await create_client(
            agent=card,
            client_config=ClientConfig(streaming=False, httpx_client=httpx_client),
        )
        try:
            for text in texts:
                message = new_text_message(text, role=Role.ROLE_USER)
                request = SendMessageRequest(message=message)
                last = None
                async for chunk in client.send_message(request):
                    last = chunk
                if last is None:
                    raise RuntimeError("A2A SDK client returned no response")
                records.append(_text_from_sdk(last))
            return records
        finally:
            await client.close()


async def mcp_session(origin: str, headers: dict[str, str]) -> dict[str, Any]:
    http = create_mcp_http_client(headers=headers or None)
    async with http:
        transport = streamable_http_client(f"{origin.rstrip('/')}/mcp", http_client=http)
        async with Client(transport) as client:
            catalog = _mcp_object(await client.call_tool("get_catalog", {"catalog": "so101"}))
            negative = _mcp_object(await client.call_tool("get_part", {"part_id": NEGATIVE_TEXT}))
            c046 = _mcp_object(await client.call_tool("get_part", {"part_id": C046}))
            openarm_p = _mcp_object(await client.call_tool("get_part", {"part_id": OPENARM_P}))
            openarm = _mcp_object(await client.call_tool("get_part", {"part_id": OPENARM}))
            return {
                "protocol_version": client.protocol_version,
                "catalog": catalog,
                "negative": negative,
                "c046": c046,
                "openarm_p": openarm_p,
                "openarm": openarm,
            }


def prime(origin: str, headers: dict[str, str]) -> dict[str, Any]:
    origin = origin.rstrip("/")
    with httpx.Client(headers=headers, timeout=20.0, verify=True, follow_redirects=False) as http:
        index_response = http.get(f"{origin}/")
        index_response.raise_for_status()
        index = index_response.json()
        card_url = index.get("a2a_card") or f"{origin}/.well-known/agent-card.json"
        llms_url = index.get("llms") or f"{origin}/llms.txt"
        card_response = http.get(card_url)
        card_response.raise_for_status()
        card = card_response.json()
        llms_response = http.get(llms_url)
        llms_response.raise_for_status()
        llms_text = llms_response.text
        public = {}
        for call in index.get("calls") or []:
            if call.get("method") == "GET" and call.get("url"):
                response = http.get(call["url"])
                public[call["url"]] = {
                    "status": response.status_code,
                    "sha256": sha256_bytes(response.content),
                    "body": response.json(),
                }
    parsed = parse_agent_card(card)
    return {
        "index_status": index_response.status_code,
        "index_sha256": sha256_bytes(index_response.content),
        "index": index,
        "card_url": card_url,
        "card_status": card_response.status_code,
        "card_sha256": sha256_bytes(card_response.content),
        "card_content_type": card_response.headers.get("content-type"),
        "card": card,
        "sdk_protocol_version": parsed.supported_interfaces[0].protocol_version,
        "llms_url": llms_url,
        "llms_status": llms_response.status_code,
        "llms_sha256": sha256_bytes(llms_response.content),
        "llms_prices": parse_llms_prices(llms_text),
        "llms_text": llms_text,
        "public": public,
    }


async def run(origin: str, internal_qa: bool) -> dict[str, Any]:
    origin = origin.rstrip("/")
    headers = client_headers(internal_qa)
    host = urlparse(origin).hostname or ""
    log = RequestLog(host, internal_qa)
    install_request_log(log)

    primed = prime(origin, headers)
    a2a_so101, a2a_negative, a2a_c046, a2a_openarm_p, a2a_openarm = await a2a_session(
        origin,
        [SO101_TEXT, NEGATIVE_TEXT, C046, OPENARM_P, OPENARM],
        headers,
    )
    mcp = await mcp_session(origin, headers)

    public_so101 = None
    public_openarm = None
    for url, row in primed["public"].items():
        body = row["body"]
        if body.get("catalog") == "so101":
            public_so101 = body
        elif body.get("catalog") == "openarm":
            public_openarm = body

    prices = primed["index"].get("prices") or []
    consumer_ok = (
        primed["card_status"] == 200
        and primed["sdk_protocol_version"] == "1.0"
        and primed["llms_status"] == 200
        and bool(primed["llms_prices"])
        and bool(prices)
        and a2a_so101.get("ok") is True
        and a2a_so101.get("catalog") == "so101"
        and bilingual_ok(a2a_so101)
        and a2a_negative.get("ok") is False
        and a2a_c046.get("ok") is True
        and a2a_c046.get("sku") == C046
        and bilingual_ok(a2a_c046)
        and a2a_openarm_p.get("sku") == OPENARM_P
        and a2a_openarm.get("sku") == OPENARM
        and bilingual_ok(a2a_openarm_p)
        and bilingual_ok(a2a_openarm)
        and mcp["catalog"].get("ok") is True
        and mcp["negative"].get("ok") is False
        and mcp["c046"].get("sku") == C046
        and mcp["openarm_p"].get("sku") == OPENARM_P
        and mcp["openarm"].get("sku") == OPENARM
        and public_so101 is not None
        and public_openarm is not None
        and public_so101.get("ok") is True
        and public_openarm.get("ok") is True
        and {part.get("sku") for part in public_so101.get("parts") or []} >= {"ST-3215-C044", C046}
        and {part.get("sku") for part in public_openarm.get("parts") or []} >= {OPENARM_P, OPENARM}
    )
    qa_headers_ok = True
    if internal_qa:
        qa_headers_ok = bool(log.rows) and all(row["qa_user_agent"] and row["qa_traffic"] for row in log.rows)

    public_compact = {}
    for url, row in primed["public"].items():
        public_compact[url] = {
            "status": row["status"],
            "sha256": row["sha256"],
            "catalog": row["body"].get("catalog"),
            "skus": [part.get("sku") for part in row["body"].get("parts") or []],
            "question_en": ((row["body"].get("question") or {}).get("en")),
            "question_zh": ((row["body"].get("question") or {}).get("zh")),
        }

    return {
        "origin": origin,
        "internal_qa": internal_qa,
        "card_url": primed["card_url"],
        "card_content_type": primed["card_content_type"],
        "card_name": primed["card"].get("name"),
        "card_sha256": primed["card_sha256"],
        "sdk_protocol_version": primed["sdk_protocol_version"],
        "index_sha256": primed["index_sha256"],
        "llms_sha256": primed["llms_sha256"],
        "prices": prices,
        "llms_prices": primed["llms_prices"],
        "public": public_compact,
        "a2a_so101": compact_record(a2a_so101),
        "a2a_negative": compact_record(a2a_negative),
        "a2a_c046": compact_record(a2a_c046),
        "a2a_openarm_p": compact_record(a2a_openarm_p),
        "a2a_openarm": compact_record(a2a_openarm),
        "mcp_protocol_version": mcp["protocol_version"],
        "mcp_so101": compact_record(mcp["catalog"]),
        "mcp_negative": compact_record(mcp["negative"]),
        "mcp_c046": compact_record(mcp["c046"]),
        "mcp_openarm_p": compact_record(mcp["openarm_p"]),
        "mcp_openarm": compact_record(mcp["openarm"]),
        "request_count": len(log.rows),
        "requests": log.rows,
        "qa_headers_ok": qa_headers_ok,
        "consumer_match": bool(consumer_ok and qa_headers_ok),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Read public Parts Desk records through A2A and MCP.")
    parser.add_argument("--origin", default=DEFAULT_ORIGIN, help="Service origin")
    parser.add_argument("--internal-qa", action="store_true", help="Send owner traffic headers on every request")
    args = parser.parse_args()
    try:
        result = asyncio.run(run(args.origin, args.internal_qa))
    except Exception as exc:
        json.dump({"ok": False, "error_type": type(exc).__name__, "error": str(exc)}, sys.stdout, indent=2)
        sys.stdout.write("\n")
        raise
    json.dump(result, sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write("\n")
    return 0 if result["consumer_match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
