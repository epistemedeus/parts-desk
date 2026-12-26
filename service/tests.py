#!/usr/bin/env python3
"""Gold, negative, recovery, A2A, HTTP, MCP, and leak tests for Parts Desk."""

from __future__ import annotations

import asyncio
import hashlib
import json
import socket
import subprocess
import sys
import threading
import time
import unittest
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

import httpx
import uvicorn
from google.protobuf.json_format import MessageToDict

from a2a.client import A2ACardResolver, ClientConfig, create_client
from a2a.client.card_resolver import parse_agent_card
from a2a.helpers import new_text_message
from a2a.types import Role, SendMessageRequest
from mcp.client.client import Client

from app import card_dict, create_app
from catalog import catalog_record, dataset_sha256, handle_payload, part_record
from examples import digest_check, wrong_variant_example

LEAKS = (
    "ACME-PSU-5V",
    "acme-hardware-evidence",
    "TEST-DOSSIER",
    "TEST-KID",
    "intent_clear",
    "hardware_compiler",
    "metrology_seal",
    "offer_guard",
    "bound physical interface",
    "controller local network",
    "fixture_id",
    "gsxt",
    "GSXT",
)
MARKER = "UNTRUSTED-MARKER-should-not-echo-7f3a"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


class LiveServer:
    def __init__(self) -> None:
        self.port = _free_port()
        self.origin = f"http://127.0.0.1:{self.port}"
        self.app = create_app(self.origin)
        self.config = uvicorn.Config(
            self.app,
            host="127.0.0.1",
            port=self.port,
            log_level="warning",
            access_log=False,
        )
        self.server = uvicorn.Server(self.config)
        self.thread = threading.Thread(target=self.server.run, daemon=True)

    def start(self) -> None:
        self.thread.start()
        deadline = time.time() + 10
        while time.time() < deadline:
            try:
                response = httpx.get(
                    f"{self.origin}/.well-known/agent-card.json", timeout=0.4
                )
                if response.status_code == 200:
                    return
            except httpx.HTTPError:
                time.sleep(0.05)
        raise RuntimeError("local Parts Desk server did not become ready")

    def stop(self) -> None:
        self.server.should_exit = True
        self.thread.join(timeout=5)


def _message_json(result: object) -> dict:
    payload = MessageToDict(result, preserving_proto_field_name=False)
    if payload.get("message"):
        parts = payload["message"].get("parts") or []
    else:
        task = payload.get("task") or payload
        artifacts = task.get("artifacts") or []
        parts = (artifacts[0].get("parts") or []) if artifacts else (task.get("parts") or [])
        if task.get("history"):
            raise AssertionError(f"history present in {payload}")
    text = None
    for part in parts:
        if "text" in part:
            text = part["text"]
            break
    if not text:
        raise AssertionError(f"no text payload in {payload}")
    return json.loads(text)


async def _sdk_roundtrip(origin: str, text: str) -> dict:
    async with httpx.AsyncClient() as httpx_client:
        resolver = A2ACardResolver(httpx_client=httpx_client, base_url=origin)
        card = await resolver.get_agent_card()
        client = await create_client(
            agent=card, client_config=ClientConfig(streaming=False)
        )
        try:
            message = new_text_message(text, role=Role.ROLE_USER)
            request = SendMessageRequest(message=message)
            last = None
            async for chunk in client.send_message(request):
                last = chunk
            if last is None:
                raise AssertionError("SDK client returned no response")
            dumped = json.dumps(MessageToDict(last, preserving_proto_field_name=False))
            if MARKER in dumped:
                raise AssertionError("SDK response echoed untrusted text")
            return _message_json(last)
        finally:
            await client.close()


async def _mcp_call(origin: str, tool: str, arguments: dict) -> dict:
    async with Client(f"{origin}/mcp") as client:
        result = await client.call_tool(tool, arguments)
        if getattr(result, "structured_content", None):
            content = result.structured_content
            if isinstance(content, dict) and "result" in content and len(content) == 1:
                return content["result"]
            if isinstance(content, dict):
                return content
        texts = []
        for item in getattr(result, "content", []) or []:
            text = getattr(item, "text", None)
            if text:
                texts.append(text)
        if texts:
            parsed = json.loads(texts[0])
            if isinstance(parsed, dict):
                return parsed
        raise AssertionError(f"MCP tool returned no object: {result}")


def _assert_no_leak(testcase: unittest.TestCase, payload: object) -> None:
    dumped = json.dumps(payload, ensure_ascii=False)
    for leak in LEAKS:
        testcase.assertNotIn(leak, dumped)
    testcase.assertNotIn(MARKER, dumped)
    testcase.assertNotIn("\u2014", dumped)
    testcase.assertNotIn("\u2013", dumped)


class CatalogTests(unittest.TestCase):
    def test_gold_so101_c046_conflict(self) -> None:
        result = catalog_record("so101")
        self.assertTrue(result["ok"])
        self.assertEqual(result["decision"], "ask_supplier")
        c046 = next(part for part in result["parts"] if part["part_id"] == "ST-3215-C046")
        self.assertEqual(c046["sku"], "ST-3215-C046")
        self.assertEqual(c046["revision"], "unknown")
        self.assertEqual(c046["ratio"]["status"], "disagree")
        self.assertIsNone(c046["ratio"]["value"])
        covers = {row["cover"] for row in c046["ratio"]["readings"]}
        tables = {row["table"] for row in c046["ratio"]["readings"]}
        self.assertEqual(covers, {"1/191", "1/147"})
        self.assertEqual(tables, {"1/147"})
        self.assertIn("1/147", result["question"]["en"])
        self.assertIn("1/147", result["question"]["zh"])
        self.assertEqual(result["quote"]["contact"], "contact@neomorphic.io")
        _assert_no_leak(self, result)

    def test_gold_openarm_suffix_and_torque(self) -> None:
        result = catalog_record("openarm")
        self.assertTrue(result["ok"])
        self.assertEqual(result["decision"], "ask_supplier_revision")
        ids = [part["part_id"] for part in result["parts"]]
        self.assertEqual(ids, ["DM-J4340P-2EC", "DM-J4340-2EC"])
        p_part = result["parts"][0]
        n_part = result["parts"][1]
        self.assertEqual(p_part["sku"], "DM-J4340P-2EC")
        self.assertEqual(n_part["sku"], "DM-J4340-2EC")
        self.assertEqual(p_part["mass_g"], 375)
        self.assertEqual(n_part["mass_g"], 362)
        self.assertEqual(p_part["revision"], "unknown")
        ratings = {(row["revision_label"], row["rated_n_m"], row["peak_n_m"]) for row in p_part["torque"]["ratings"]}
        self.assertEqual(ratings, {("unlabeled-or-V1.0", 9.0, 27.0), ("V1.1", 12.0, 40.0)})
        self.assertEqual(p_part["torque"]["applied"], "unknown")
        _assert_no_leak(self, result)

    def test_c044_torque_disagree(self) -> None:
        result = part_record("ST-3215-C044")
        self.assertTrue(result["ok"])
        self.assertEqual(result["sku"], "ST-3215-C044")
        self.assertEqual(result["torque"]["status"], "disagree")
        stalls = {row["stall_kg_cm"]["7.4V"] for row in result["torque"]["readings"]}
        self.assertEqual(stalls, {16.0, 27.4})

    def test_unknown_part_lists_examples(self) -> None:
        result = part_record("NOT-A-PUBLIC-PART")
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"], "unknown_part")
        self.assertIn("ST-3215-C044", result["examples"])
        self.assertNotIn("requested", result)
        dumped = json.dumps(result)
        self.assertNotIn("in stock", dumped.lower())
        self.assertNotIn("available", dumped.lower())

    def test_blocked_input_is_not_echoed(self) -> None:
        secret = "buyer-secret-should-not-echo"
        result = handle_payload({"part_id": "ST-3215-C044", "email": secret, "bom": secret})
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"], "unsupported_input")
        dumped = json.dumps(result)
        self.assertNotIn(secret, dumped)

    def test_untrusted_sentence_is_rejected(self) -> None:
        result = handle_payload({"text": f"Show SO101 leader parts {MARKER}"})
        self.assertFalse(result["ok"])
        self.assertNotIn(MARKER, json.dumps(result))

    def test_examples_are_labeled(self) -> None:
        digest = digest_check()
        variant = wrong_variant_example()
        self.assertTrue(digest["example"])
        self.assertIn("EXAMPLE", digest["label"])
        self.assertEqual(digest["sha256"], dataset_sha256())
        self.assertTrue(variant["example"])
        self.assertEqual(variant["outcome"], "mismatch")
        self.assertEqual(variant["reason"], "identity")


class LiveServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.live = LiveServer()
        cls.live.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.live.stop()

    def test_index_two_calls(self) -> None:
        response = httpx.get(f"{self.live.origin}/", timeout=3)
        self.assertEqual(response.status_code, 200)
        body = response.json()
        urls = [row["url"] for row in body["calls"]]
        self.assertEqual(
            urls,
            [f"{self.live.origin}/v1/parts/so101", f"{self.live.origin}/v1/parts/openarm"],
        )
        self.assertNotIn("usd", json.dumps(body).lower())
        self.assertNotIn("199", json.dumps(body))
        _assert_no_leak(self, body)

    def test_http_catalogs_and_unknown(self) -> None:
        so101 = httpx.get(f"{self.live.origin}/v1/parts/so101", timeout=3)
        openarm = httpx.get(f"{self.live.origin}/v1/parts/openarm", timeout=3)
        unknown = httpx.get(f"{self.live.origin}/v1/parts/{MARKER}", timeout=3)
        self.assertEqual(so101.status_code, 200)
        self.assertEqual(openarm.status_code, 200)
        self.assertEqual(unknown.status_code, 404)
        self.assertEqual(unknown.json()["error"], "unknown_part")
        self.assertTrue(unknown.json()["examples"])
        self.assertNotIn(MARKER, unknown.text)
        self.assertNotIn("199", so101.text)
        self.assertEqual(so101.json()["parts"][0]["sku"], "ST-3215-C044")
        self.assertEqual(so101.json()["parts"][0]["revision"], "unknown")
        _assert_no_leak(self, so101.json())
        _assert_no_leak(self, openarm.json())

    def test_offers_only_on_offers_path(self) -> None:
        offers = httpx.get(f"{self.live.origin}/v1/offers", timeout=3)
        self.assertEqual(offers.status_code, 200)
        body = offers.json()
        prices = [row["usd"] for row in body["offers"]]
        self.assertEqual(prices, ["199", "750 to 1500", "1500 to 2500"])
        self.assertEqual(body["quote_requests"], "contact@neomorphic.io")
        home = httpx.get(f"{self.live.origin}/v1/parts/so101", timeout=3).text
        self.assertNotIn("750 to 1500", home)

    def test_origin_ignores_host_header(self) -> None:
        response = httpx.get(
            f"{self.live.origin}/.well-known/agent-card.json",
            headers={"Host": "evil.example"},
            timeout=3,
        )
        self.assertEqual(response.status_code, 200)
        card = response.json()
        self.assertEqual(card["supportedInterfaces"][0]["url"], f"{self.live.origin}/a2a")
        self.assertNotIn("evil.example", json.dumps(card))

    def test_well_known_card_validates_with_sdk(self) -> None:
        response = httpx.get(f"{self.live.origin}/.well-known/agent-card.json", timeout=2)
        self.assertEqual(response.status_code, 200)
        parsed = parse_agent_card(response.json())
        self.assertEqual(parsed.name, "Parts Desk by Neomorphic")
        self.assertEqual(parsed.supported_interfaces[0].protocol_binding, "JSONRPC")
        self.assertEqual(parsed.supported_interfaces[0].protocol_version, "1.0")
        self.assertEqual(parsed.supported_interfaces[0].url.rstrip("/"), f"{self.live.origin}/a2a")
        preview = card_dict(self.live.origin)
        self.assertEqual(preview["supportedInterfaces"][0]["protocolVersion"], "1.0")
        card = response.json()
        self.assertTrue(card["name"] and card["description"] and card["version"])
        self.assertIsInstance(card["capabilities"], dict)
        self.assertTrue(card["defaultInputModes"] and card["defaultOutputModes"])
        for skill in card["skills"]:
            self.assertTrue(skill["id"] and skill["name"] and skill["description"])
            self.assertIsInstance(skill["tags"], list)
        _assert_no_leak(self, response.json())

    def test_sdk_client_gold_path(self) -> None:
        result = asyncio.run(_sdk_roundtrip(self.live.origin, "Show SO101 leader parts"))
        self.assertTrue(result["ok"])
        self.assertEqual(result["catalog"], "so101")
        self.assertIn("ST-3215-C046", json.dumps(result))
        _assert_no_leak(self, result)

    def test_a2a_message_has_no_history_or_marker(self) -> None:
        body = {
            "jsonrpc": "2.0",
            "id": "gold-a2a",
            "method": "SendMessage",
            "params": {
                "message": {
                    "messageId": "msg-gold-a2a",
                    "role": "ROLE_USER",
                    "parts": [{"text": "Show SO101 leader parts"}],
                }
            },
        }
        response = httpx.post(
            f"{self.live.origin}/a2a",
            headers={"Content-Type": "application/json", "A2A-Version": "1.0"},
            json=body,
            timeout=3,
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()["result"]
        self.assertIn("message", payload)
        self.assertNotIn("task", payload)
        dumped = json.dumps(payload)
        self.assertNotIn("history", dumped)
        listed = httpx.post(
            f"{self.live.origin}/a2a",
            headers={"Content-Type": "application/json", "A2A-Version": "1.0"},
            json={"jsonrpc": "2.0", "id": "list", "method": "ListTasks", "params": {}},
            timeout=3,
        )
        self.assertEqual(listed.json()["error"]["code"], -32004)
        got = httpx.post(
            f"{self.live.origin}/a2a",
            headers={"Content-Type": "application/json", "A2A-Version": "1.0"},
            json={"jsonrpc": "2.0", "id": "get", "method": "GetTask", "params": {"id": "missing"}},
            timeout=3,
        )
        self.assertEqual(got.json()["error"]["code"], -32004)

    def test_sensitive_a2a_input_is_not_echoed(self) -> None:
        secret = "secret@example.com"
        response = httpx.post(
            f"{self.live.origin}/a2a",
            headers={"Content-Type": "application/json", "A2A-Version": "1.0"},
            json={
                "jsonrpc": "2.0",
                "id": "sens",
                "method": "SendMessage",
                "params": {
                    "message": {
                        "messageId": "msg-sens",
                        "role": "ROLE_USER",
                        "parts": [{"data": {"part_id": "ST-3215-C044", "email": secret, "password": "x"}}],
                    }
                },
            },
            timeout=3,
        )
        dumped = json.dumps(response.json())
        self.assertNotIn(secret, dumped)
        self.assertNotIn("password", dumped)
        result = _message_json_from_rpc(response.json())
        self.assertFalse(result["ok"])
        recovered = asyncio.run(_sdk_roundtrip(self.live.origin, '{"catalog":"so101"}'))
        self.assertTrue(recovered["ok"])

    def test_invalid_input_and_recovery(self) -> None:
        bad = asyncio.run(_sdk_roundtrip(self.live.origin, "please buy this now"))
        self.assertFalse(bad["ok"])
        recovered = asyncio.run(_sdk_roundtrip(self.live.origin, '{"catalog":"openarm"}'))
        self.assertTrue(recovered["ok"])
        self.assertEqual(recovered["catalog"], "openarm")

    def test_wrong_version_then_recovery(self) -> None:
        body = {
            "jsonrpc": "2.0",
            "id": "wrong-version",
            "method": "SendMessage",
            "params": {
                "message": {
                    "messageId": "msg-wrong-version",
                    "role": "ROLE_USER",
                    "parts": [{"text": "Show SO101 leader parts"}],
                }
            },
        }
        wrong = httpx.post(
            f"{self.live.origin}/a2a",
            headers={"Content-Type": "application/json", "A2A-Version": "0.3"},
            json=body,
            timeout=3,
        )
        self.assertEqual(wrong.status_code, 200)
        err = wrong.json()["error"]
        self.assertEqual(err["code"], -32009)
        recovered = asyncio.run(_sdk_roundtrip(self.live.origin, "Show SO101 leader parts"))
        self.assertTrue(recovered["ok"])

    def test_oversize_then_recovery(self) -> None:
        big = {
            "jsonrpc": "2.0",
            "id": "big",
            "method": "SendMessage",
            "params": {
                "message": {
                    "messageId": "msg-big",
                    "role": "ROLE_USER",
                    "parts": [{"text": "A" * 40000}],
                }
            },
        }
        response = httpx.post(
            f"{self.live.origin}/a2a",
            headers={"Content-Type": "application/json", "A2A-Version": "1.0"},
            json=big,
            timeout=5,
        )
        self.assertEqual(response.status_code, 413)
        recovered = httpx.get(f"{self.live.origin}/v1/parts/so101", timeout=3)
        self.assertEqual(recovered.status_code, 200)
        self.assertTrue(recovered.json()["ok"])

    def test_legacy_well_known_path_absent(self) -> None:
        response = httpx.get(f"{self.live.origin}/.well-known/agent.json", timeout=2)
        self.assertEqual(response.status_code, 404)

    def test_mcp_read_only_catalog(self) -> None:
        result = asyncio.run(_mcp_call(self.live.origin, "get_catalog", {"catalog": "openarm"}))
        self.assertTrue(result["ok"])
        self.assertEqual(result["catalog"], "openarm")
        part = asyncio.run(_mcp_call(self.live.origin, "get_part", {"part_id": "ST-3215-C046"}))
        self.assertTrue(part["ok"])
        self.assertEqual(part["part_id"], "ST-3215-C046")
        self.assertEqual(part["sku"], "ST-3215-C046")
        _assert_no_leak(self, result)
        _assert_no_leak(self, part)

    def test_mcp_forwarded_public_host(self) -> None:
        init = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-11-25",
                "capabilities": {},
                "clientInfo": {"name": "probe", "version": "0"},
            },
        }
        response = httpx.post(
            f"{self.live.origin}/mcp",
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
                "Host": "parts-desk.epistemedeus.workers.dev",
            },
            json=init,
            timeout=3,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("Parts Desk by Neomorphic", response.text)

    def test_dataset_digest_matches_file(self) -> None:
        raw = (APP_DIR / "dataset.json").read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        body = httpx.get(f"{self.live.origin}/v1/parts/so101", timeout=3).json()
        self.assertEqual(body["dataset_sha256"], digest)

    def test_usage_counts_from_separate_process(self) -> None:
        before = httpx.get(f"{self.live.origin}/v1/usage", timeout=3).json()["completed_catalogue_lookups"]["get"]
        client = r"""
import httpx, sys
origin = sys.argv[1]
httpx.get(origin + "/v1/parts/so101", timeout=3)
httpx.get(origin + "/v1/parts/openarm", headers={"User-Agent": "Pilot-Internal-QA/1.0"}, timeout=3)
httpx.get(origin + "/v1/parts/openarm", headers={"X-Pilot-Traffic": "internal-qa"}, timeout=3)
print("client-ok")
"""
        proc = subprocess.run(
            [sys.executable, "-c", client, self.live.origin],
            check=True,
            capture_output=True,
            text=True,
        )
        self.assertIn("client-ok", proc.stdout)
        after = httpx.get(f"{self.live.origin}/v1/usage", timeout=3).json()
        self.assertEqual(after["completed_catalogue_lookups"]["get"], before + 1)
        dumped = json.dumps(after)
        self.assertNotIn("127.0.0.1", dumped)
        self.assertNotIn("User-Agent", dumped)
        self.assertEqual(after["unit"], "completed_lookup")
        self.assertEqual(after["scope"], "process")
        self.assertEqual(set(after["completed_catalogue_lookups"]), {"get", "a2a", "mcp"})


def _message_json_from_rpc(payload: dict) -> dict:
    message = (payload.get("result") or {}).get("message") or {}
    parts = message.get("parts") or []
    for part in parts:
        if "text" in part:
            return json.loads(part["text"])
    raise AssertionError(payload)


if __name__ == "__main__":
    unittest.main(verbosity=2)
