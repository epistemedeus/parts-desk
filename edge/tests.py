#!/usr/bin/env python3
"""Gold, negative, recovery, A2A, MCP, and workerd checks for the Worker desk."""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import io
import json
import shutil
import tempfile
import threading
import zipfile
from http.server import BaseHTTPRequestHandler, HTTPServer
import os
import subprocess
import sys
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import httpx
from google.protobuf.json_format import MessageToDict

from a2a.client import A2ACardResolver, ClientConfig, create_client
from a2a.client.card_resolver import parse_agent_card
from a2a.helpers import new_text_message
from a2a.types import Role, SendMessageRequest
from mcp.client.client import Client

from generate import render
from pack_kit import OFFLINE, archive
from catalog import catalog_record, dataset_sha256, part_record

WORKERD = Path(os.environ.get("WORKERD_BIN", "workerd"))
ORIGIN = os.environ.get("PARTS_DESK_TEST_ORIGIN", "http://127.0.0.1:8787")
MARKER = "UNTRUSTED-MARKER-should-not-echo-7f3a"
LEAKS = (
    "ACME-PSU-5V",
    "TEST-DOSSIER",
    "intent_clear",
    "hardware_compiler",
    "fixture_id",
    "hf.space",
    "huggingface",
)
DATASET_SHA = "fbfdf895a066ca29e836274a2a9bf289b53b6cbcbf3ba94bd307b0819b566ad6"
SKUS = ("ST-3215-C044", "ST-3215-C046", "DM-J4340P-2EC", "DM-J4340-2EC")


def _assert_no_leak(testcase: unittest.TestCase, payload: object) -> None:
    dumped = json.dumps(payload, ensure_ascii=False)
    for leak in LEAKS:
        testcase.assertNotIn(leak, dumped)
    testcase.assertNotIn(MARKER, dumped)
    testcase.assertNotIn("\u2014", dumped)
    testcase.assertNotIn("\u2013", dumped)


def _message_record(payload: dict) -> dict:
    message = (payload.get("result") or {}).get("message") or payload.get("message") or {}
    parts = message.get("parts") or []
    data = None
    text = None
    for part in parts:
        if "data" in part and isinstance(part["data"], dict):
            data = part["data"]
        if "text" in part:
            text = part["text"]
    if data is not None:
        if text:
            parsed = json.loads(text)
            if parsed != data:
                raise AssertionError("A2A text and data parts disagree")
        return data
    if text:
        return json.loads(text)
    raise AssertionError(payload)


class WorkerdServer:
    def __init__(self) -> None:
        self.proc: subprocess.Popen[str] | None = None

    def start(self) -> None:
        env = os.environ.copy()
        env.pop("WORKERD_OTEL", None)
        env.pop("OTEL_EXPORTER_OTLP_ENDPOINT", None)
        self.proc = subprocess.Popen(
            [str(WORKERD), "serve", str(HERE / "workerd.capnp"), "config"],
            cwd=str(HERE),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            env=env,
        )
        deadline = time.time() + 8
        while time.time() < deadline:
            if self.proc.poll() is not None:
                out = self.proc.stdout.read() if self.proc.stdout else ""
                raise RuntimeError(f"workerd exited early: {out}")
            try:
                response = httpx.get(f"{ORIGIN}/.well-known/agent-card.json", timeout=0.3)
                if response.status_code == 200:
                    return
            except httpx.HTTPError:
                time.sleep(0.05)
        raise RuntimeError("workerd did not become ready")

    def stop(self) -> None:
        if not self.proc:
            return
        self.proc.terminate()
        try:
            self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait(timeout=5)


async def _sdk_roundtrip(text: str) -> dict:
    async with httpx.AsyncClient() as httpx_client:
        resolver = A2ACardResolver(httpx_client=httpx_client, base_url=ORIGIN)
        card = await resolver.get_agent_card()
        client = await create_client(agent=card, client_config=ClientConfig(streaming=False))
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
            payload = MessageToDict(last, preserving_proto_field_name=False)
            if payload.get("message"):
                parts = payload["message"].get("parts") or []
            else:
                task = payload.get("task") or payload
                artifacts = task.get("artifacts") or []
                parts = (artifacts[0].get("parts") or []) if artifacts else (task.get("parts") or [])
            data = None
            text_part = None
            for part in parts:
                if isinstance(part.get("data"), dict):
                    data = part["data"]
                if "text" in part:
                    text_part = part["text"]
            if data is not None:
                return data
            if text_part:
                return json.loads(text_part)
            raise AssertionError(payload)
        finally:
            await client.close()


async def _mcp_call(tool: str, arguments: dict) -> dict:
    async with Client(f"{ORIGIN}/mcp") as client:
        result = await client.call_tool(tool, arguments)
        if getattr(result, "structured_content", None):
            content = result.structured_content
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


class FileTests(unittest.TestCase):
    def test_generated_files_and_archive(self):
        self.assertEqual((HERE / "worker.js").read_bytes(), render())
        for row in json.loads((HERE / "release.json").read_bytes())["public_files"]:
            data = (HERE / row["file"]).read_bytes()
            self.assertEqual((len(data), hashlib.sha256(data).hexdigest()), (row["bytes"], row["sha256"]))
        with zipfile.ZipFile(io.BytesIO(archive())) as kit:
            names = sorted("offline/" + p.name for p in OFFLINE.iterdir())
            self.assertEqual(len(names), 13)
            self.assertEqual(kit.namelist(), names)
            for name in names:
                self.assertEqual(kit.read(name), (HERE.parent / name).read_bytes())

    def test_pack_rejects_dirty_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = shutil.copytree(OFFLINE, Path(tmp) / "offline")
            path = root / "sample.json"
            path.unlink()
            with self.assertRaises(ValueError):
                archive(root)
            path.symlink_to(OFFLINE / path.name)
            with self.assertRaises(ValueError):
                archive(root)
            path.unlink()
            data = (OFFLINE / path.name).read_bytes()
            path.write_bytes(b"!" + data[1:])
            with self.assertRaises(ValueError):
                archive(root)
            path.write_bytes(data)
            self.assertEqual(archive(root), archive())
            (root / ".extra").touch()
            with self.assertRaises(ValueError):
                archive(root)

    def test_dataset_bytes_and_worker_size(self) -> None:
        raw = (HERE / "dataset.json").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), DATASET_SHA)
        self.assertEqual(dataset_sha256(), DATASET_SHA)
        worker = (HERE / "worker.js").read_bytes()
        self.assertLess(len(worker), 80 * 1024)
        self.assertIn(b"export default", worker)
        self.assertNotIn(b"hf.space", worker)
        self.assertNotIn(b"huggingface", worker.lower())


class LiveWorkerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = WorkerdServer()
        cls.server.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.stop()

    def test_gold_http_parity_with_python(self) -> None:
        for catalog_id in ("so101", "openarm"):
            response = httpx.get(f"{ORIGIN}/v1/parts/{catalog_id}", timeout=3)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), catalog_record(catalog_id))
            _assert_no_leak(self, response.json())
        for sku in SKUS:
            response = httpx.get(f"{ORIGIN}/v1/parts/{sku}", timeout=3)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), part_record(sku))
            self.assertEqual(response.json()["sku"], sku)
            _assert_no_leak(self, response.json())
        so101 = httpx.get(f"{ORIGIN}/v1/parts/so101", timeout=3).json()
        self.assertEqual(so101["decision"], "ask_supplier")
        self.assertIn("1/147", so101["question"]["en"])
        self.assertIn("1/147", so101["question"]["zh"])
        openarm = httpx.get(f"{ORIGIN}/v1/parts/openarm", timeout=3).json()
        self.assertEqual(openarm["decision"], "ask_supplier_revision")
        self.assertEqual([part["part_id"] for part in openarm["parts"]], ["DM-J4340P-2EC", "DM-J4340-2EC"])

    def test_head_matches_get_without_body(self) -> None:
        get = httpx.get(f"{ORIGIN}/v1/parts/ST-3215-C046", timeout=3)
        head = httpx.head(f"{ORIGIN}/v1/parts/ST-3215-C046", timeout=3)
        self.assertEqual(head.status_code, 200)
        self.assertEqual(head.content, b"")
        self.assertEqual(head.headers.get("content-type"), get.headers.get("content-type"))

    def test_unknown_id_and_recovery(self) -> None:
        unknown = httpx.get(f"{ORIGIN}/v1/parts/{MARKER}", timeout=3)
        self.assertEqual(unknown.status_code, 404)
        body = unknown.json()
        self.assertEqual(body["error"], "unknown_part")
        self.assertEqual(body, part_record(MARKER))
        self.assertNotIn(MARKER, unknown.text)
        recovered = httpx.get(f"{ORIGIN}/v1/parts/openarm", timeout=3)
        self.assertEqual(recovered.status_code, 200)
        self.assertTrue(recovered.json()["ok"])

    def test_offers_prices_and_contact(self) -> None:
        offers = httpx.get(f"{ORIGIN}/v1/offers", timeout=3)
        self.assertEqual(offers.status_code, 200)
        body = offers.json()
        self.assertEqual([row["usd"] for row in body["offers"]], ["199", "750 to 1500", "1500 to 2500"])
        self.assertEqual(body["quote_requests"], "contact@neomorphic.io")
        home = httpx.get(f"{ORIGIN}/", timeout=3).json()
        self.assertEqual(home["quote_requests"], "contact@neomorphic.io")
        self.assertEqual([row["usd"] for row in home["prices"]], ["199", "750 to 1500", "1500 to 2500"])
        self.assertEqual(
            [row["url"] for row in home["calls"]],
            [f"{ORIGIN}/v1/parts/so101", f"{ORIGIN}/v1/parts/openarm"],
        )
        _assert_no_leak(self, home)
        llms = httpx.get(f"{ORIGIN}/llms.txt", timeout=3)
        self.assertEqual(llms.status_code, 200)
        self.assertIn("contact@neomorphic.io", llms.text)
        self.assertIn("USD 199", llms.text)
        self.assertNotIn("hf.space", llms.text)

    def test_origin_ignores_foreign_host(self) -> None:
        response = httpx.get(
            f"{ORIGIN}/.well-known/agent-card.json",
            headers={"Host": "evil.example"},
            timeout=3,
        )
        self.assertEqual(response.status_code, 200)
        dumped = json.dumps(response.json())
        self.assertNotIn("evil.example", dumped)
        card = response.json()
        self.assertTrue(card["supportedInterfaces"][0]["url"].endswith("/a2a"))
        parsed = parse_agent_card(httpx.get(f"{ORIGIN}/.well-known/agent-card.json", timeout=3).json())
        self.assertEqual(parsed.supported_interfaces[0].protocol_version, "1.0")

    def test_sdk_client_gold_unknown_recovery(self) -> None:
        gold = asyncio.run(_sdk_roundtrip("Show SO101 leader parts"))
        self.assertEqual(gold, catalog_record("so101"))
        bad = asyncio.run(_sdk_roundtrip("please buy this now"))
        self.assertFalse(bad["ok"])
        recovered = asyncio.run(_sdk_roundtrip('{"catalog":"openarm"}'))
        self.assertEqual(recovered, catalog_record("openarm"))

    def test_a2a_text_and_data_no_task(self) -> None:
        response = httpx.post(
            f"{ORIGIN}/a2a",
            headers={"Content-Type": "application/json", "A2A-Version": "1.0"},
            json={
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
            },
            timeout=3,
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()["result"]
        self.assertIn("message", payload)
        self.assertNotIn("task", payload)
        kinds = {next(iter(part)) for part in payload["message"]["parts"]}
        self.assertIn("text", kinds)
        self.assertIn("data", kinds)
        self.assertEqual(_message_record(response.json()), catalog_record("so101"))
        listed = httpx.post(
            f"{ORIGIN}/a2a",
            headers={"Content-Type": "application/json", "A2A-Version": "1.0"},
            json={"jsonrpc": "2.0", "id": "list", "method": "ListTasks", "params": {}},
            timeout=3,
        )
        self.assertEqual(listed.json()["error"]["code"], -32004)

    def test_sensitive_input_not_echoed_then_recovery(self) -> None:
        secret = "secret@example.com"
        response = httpx.post(
            f"{ORIGIN}/a2a",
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
        self.assertFalse(_message_record(response.json())["ok"])
        recovered = asyncio.run(_sdk_roundtrip('{"catalog":"so101"}'))
        self.assertTrue(recovered["ok"])

    def test_wrong_version_oversize_and_recovery(self) -> None:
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
            f"{ORIGIN}/a2a",
            headers={"Content-Type": "application/json", "A2A-Version": "0.3"},
            json=body,
            timeout=3,
        )
        self.assertEqual(wrong.json()["error"]["code"], -32009)
        recovered = asyncio.run(_sdk_roundtrip("Show SO101 leader parts"))
        self.assertTrue(recovered["ok"])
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
        oversize = httpx.post(
            f"{ORIGIN}/a2a",
            headers={"Content-Type": "application/json", "A2A-Version": "1.0"},
            json=big,
            timeout=5,
        )
        self.assertEqual(oversize.status_code, 413)
        again = httpx.get(f"{ORIGIN}/v1/parts/so101", timeout=3)
        self.assertEqual(again.status_code, 200)

    def test_mcp_client_gold_unknown_recovery(self) -> None:
        catalog = asyncio.run(_mcp_call("get_catalog", {"catalog": "openarm"}))
        self.assertEqual(catalog, catalog_record("openarm"))
        part = asyncio.run(_mcp_call("get_part", {"part_id": "ST-3215-C046"}))
        self.assertEqual(part, part_record("ST-3215-C046"))
        unknown = asyncio.run(_mcp_call("get_part", {"part_id": MARKER}))
        self.assertFalse(unknown["ok"])
        self.assertNotIn(MARKER, json.dumps(unknown))
        recovered = asyncio.run(_mcp_call("get_catalog", {"catalog": "so101"}))
        self.assertEqual(recovered["decision"], "ask_supplier")
        _assert_no_leak(self, catalog)
        _assert_no_leak(self, part)

    def test_usage_counts_and_qa_exclusion(self) -> None:
        before = httpx.get(f"{ORIGIN}/v1/usage", timeout=3).json()
        self.assertEqual(before["storage"], "in-memory")
        self.assertIn("not durable metrics", before["note"])
        start = before["completed_catalogue_lookups"]["get"]
        httpx.get(f"{ORIGIN}/v1/parts/so101", timeout=3)
        httpx.get(f"{ORIGIN}/v1/parts/openarm", headers={"User-Agent": "Pilot-Internal-QA/1.0"}, timeout=3)
        httpx.get(f"{ORIGIN}/v1/parts/openarm", headers={"X-Pilot-Traffic": "internal-qa"}, timeout=3)
        after = httpx.get(f"{ORIGIN}/v1/usage", timeout=3).json()
        self.assertEqual(after["completed_catalogue_lookups"]["get"], start + 1)
        a2a_before = after["completed_catalogue_lookups"]["a2a"]
        httpx.post(
            f"{ORIGIN}/a2a",
            headers={
                "Content-Type": "application/json",
                "A2A-Version": "1.0",
                "X-Pilot-Traffic": "internal-qa",
            },
            json={
                "jsonrpc": "2.0",
                "id": "qa",
                "method": "SendMessage",
                "params": {
                    "message": {
                        "messageId": "msg-qa",
                        "role": "ROLE_USER",
                        "parts": [{"text": "Show SO101 leader parts"}],
                    }
                },
            },
            timeout=3,
        )
        a2a_after = httpx.get(f"{ORIGIN}/v1/usage", timeout=3).json()
        self.assertEqual(a2a_after["completed_catalogue_lookups"]["a2a"], a2a_before)
        mcp_before = a2a_after["completed_catalogue_lookups"]["mcp"]
        httpx.post(
            f"{ORIGIN}/mcp",
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
                "MCP-Protocol-Version": "2026-07-28",
                "Mcp-Method": "tools/call",
                "Mcp-Name": "get_part",
                "X-Pilot-Traffic": "internal-qa",
            },
            json={
                "jsonrpc": "2.0",
                "id": 9,
                "method": "tools/call",
                "params": {
                    "name": "get_part",
                    "arguments": {"part_id": "ST-3215-C046"},
                    "_meta": {
                        "io.modelcontextprotocol/protocolVersion": "2026-07-28",
                        "io.modelcontextprotocol/clientCapabilities": {},
                    },
                },
            },
            timeout=3,
        )
        mcp_after = httpx.get(f"{ORIGIN}/v1/usage", timeout=3).json()
        self.assertEqual(mcp_after["completed_catalogue_lookups"]["mcp"], mcp_before)

    def test_legacy_card_path_absent(self) -> None:
        response = httpx.get(f"{ORIGIN}/.well-known/agent.json", timeout=2)
        self.assertEqual(response.status_code, 404)

    @unittest.skipUnless(os.environ.get("TEST_KIT_INSTALL") == "1", "optional clean venv install")
    def test_kit_install(self):
        recipe = httpx.get(f"{ORIGIN}/v1/kit", timeout=3).json()
        payload = archive()
        requests = []

        class Asset(BaseHTTPRequestHandler):
            def do_GET(self):
                requests.append(self.path)
                self.send_response(status)
                self.end_headers()
                self.wfile.write(content)

        with (
            HTTPServer(("127.0.0.1", 0), Asset) as server,
            tempfile.TemporaryDirectory() as tmp,
            contextlib.ExitStack() as cleanup,
        ):
            url = f"http://127.0.0.1:{server.server_port}/parts-kit.zip"
            command = recipe["commands"][0].replace(recipe["download_url"], url)
            thread = threading.Thread(target=server.serve_forever)
            thread.start()

            cleanup.callback(thread.join)
            cleanup.callback(server.shutdown)

            def run(cmd):
                return subprocess.run(["sh", "-c", cmd], cwd=tmp, text=True, capture_output=True, timeout=180)

            root = Path(tmp)
            sentinel = root / ".keep"
            sentinel.write_bytes(b"buyer")
            status, content = 200, payload
            self.assertIn("empty directory", run(command).stderr)
            self.assertEqual(requests, [])
            self.assertEqual(sentinel.read_bytes(), b"buyer")
            sentinel.unlink()
            for status, content in [(404, payload), (200, payload[:-1]), (200, b"!" + payload[1:])]:
                result = run(command)
                self.assertNotEqual(result.returncode, 0)
                if status == 200:
                    self.assertIn("failed verification", result.stderr)
                self.assertEqual(list(root.iterdir()), [])
            status, content = 200, payload
            result = run(command)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(requests, ["/parts-kit.zip"] * 4)
            sample = json.loads(result.stdout[result.stdout.index("{"):])
            # The recipe summarizes the CLI limits in a separate note.
            for key, value in recipe["sample"].items():
                if key != "note":
                    self.assertEqual(sample[key], value, key)
            for check in recipe["commands"][1:]:
                result = run(check)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_kit_get_head_and_typed_fields(self) -> None:
        response = httpx.get(f"{ORIGIN}/v1/kit", timeout=3)
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body["ok"])
        self.assertEqual(body["skill"], "Get the parts kit")
        self.assertEqual(body["invoke"], "Get the parts kit")
        self.assertEqual(body["selector"], {"operation": "kit"})
        self.assertEqual(body["repo"], "https://github.com/epistemedeus/parts-desk")
        self.assertEqual(body["release_file"], "offline/release.json")
        self.assertEqual(
            body["release_sha256"],
            "53faa117e90f2e02e37f9b664c026783ee35dc8732ad500e9b3c694adc217a3b",
        )
        self.assertEqual(body["download_url"], body["repo"] + "/releases/download/parts-kit-v1.0.1/parts-kit.zip")
        self.assertEqual(body["archive_bytes"], len(archive()))
        self.assertEqual(body["archive_sha256"], hashlib.sha256(archive()).hexdigest())
        for key in ("download_url", "archive_sha256", "release_sha256", "archive_bytes"):
            self.assertIn(str(body[key]), body["commands"][0])
        self.assertTrue(body["commands"])
        self.assertTrue(any("client.py sample" in cmd for cmd in body["commands"]))
        self.assertTrue(any("self-test" in cmd for cmd in body["commands"]))
        self.assertFalse(any("envelope.json" in cmd or "pins.json" in cmd for cmd in body["commands"]))
        self.assertTrue(body["sample"]["ok"])
        self.assertTrue(body["sample"]["feasible"])
        self.assertEqual(body["sample"]["status"], "optimal")
        self.assertEqual(body["quote"], f"{ORIGIN}/v1/offers")
        self.assertEqual(body["quote_requests"], "contact@neomorphic.io")
        self.assertEqual(body["quote_usd"], "199")
        self.assertTrue(body["local_only"])
        self.assertNotIn("catalog", body)
        self.assertNotIn("part_id", body)
        _assert_no_leak(self, body)
        head = httpx.head(f"{ORIGIN}/v1/kit", timeout=3)
        self.assertEqual(head.status_code, 200)
        self.assertEqual(head.content, b"")

    def test_kit_a2a_phrase_selector_and_recovery(self) -> None:
        phrase = asyncio.run(_sdk_roundtrip("Get the parts kit"))
        get_kit = httpx.get(f"{ORIGIN}/v1/kit", timeout=3).json()
        self.assertEqual(phrase, get_kit)
        selector = asyncio.run(_sdk_roundtrip('{"operation":"kit"}'))
        self.assertEqual(selector, get_kit)
        self.assertEqual(selector["invoke"], "Get the parts kit")
        bad = asyncio.run(_sdk_roundtrip("please buy this now"))
        self.assertFalse(bad["ok"])
        recovered = asyncio.run(_sdk_roundtrip('{"catalog":"openarm"}'))
        self.assertEqual(recovered, catalog_record("openarm"))

    def test_kit_mcp_typed_and_unknown_recovery(self) -> None:
        kit = asyncio.run(_mcp_call("get_parts_kit", {}))
        get_kit = httpx.get(f"{ORIGIN}/v1/kit", timeout=3).json()
        self.assertEqual(kit, get_kit)
        listed = None

        async def _list_tools() -> list:
            async with Client(f"{ORIGIN}/mcp") as client:
                result = await client.list_tools()
                return list(getattr(result, "tools", result) or [])

        listed = asyncio.run(_list_tools())
        names = [getattr(tool, "name", None) or tool.get("name") for tool in listed]
        self.assertIn("get_parts_kit", names)
        kit_tool = next(tool for tool in listed if (getattr(tool, "name", None) or tool.get("name")) == "get_parts_kit")
        schema = getattr(kit_tool, "output_schema", None) or getattr(kit_tool, "outputSchema", None)
        if schema is None and isinstance(kit_tool, dict):
            schema = kit_tool.get("outputSchema") or kit_tool.get("output_schema")
        self.assertIsNotNone(schema)
        required = schema.get("required") if isinstance(schema, dict) else getattr(schema, "required", None)
        self.assertTrue(required)
        for key in ("ok", "skill", "repo", "release_sha256", "download_url", "archive_bytes", "archive_sha256", "setup", "commands", "sample", "quote"):
            self.assertIn(key, required)
        annotations = getattr(kit_tool, "annotations", None)
        if annotations is not None:
            read_only = getattr(annotations, "read_only_hint", None)
            if read_only is None:
                read_only = getattr(annotations, "readOnlyHint", None)
            if read_only is not None:
                self.assertTrue(read_only)
        unknown = asyncio.run(_mcp_call("get_part", {"part_id": MARKER}))
        self.assertFalse(unknown["ok"])
        recovered = asyncio.run(_mcp_call("get_catalog", {"catalog": "so101"}))
        self.assertEqual(recovered["decision"], "ask_supplier")

    def test_card_registration_and_llms_handoff(self) -> None:
        card = httpx.get(f"{ORIGIN}/.well-known/agent-card.json", timeout=3).json()
        parsed = parse_agent_card(card)
        self.assertEqual(parsed.name, "Parts Desk by Neomorphic")
        self.assertEqual(card["documentationUrl"], f"{ORIGIN}/llms.txt")
        names = [skill["name"] for skill in card["skills"]]
        self.assertIn("Get the parts kit", names)
        kit_skill = next(skill for skill in card["skills"] if skill["name"] == "Get the parts kit")
        self.assertIn("Get the parts kit", kit_skill["examples"])
        self.assertIn('{"operation":"kit"}', kit_skill["examples"])
        registration = httpx.get(f"{ORIGIN}/.well-known/agent-registration.json", timeout=3)
        self.assertEqual(registration.status_code, 200)
        body = registration.json()
        self.assertEqual(body["type"], "https://eips.ethereum.org/EIPS/eip-8004#registration-v1")
        self.assertEqual(body["name"], card["name"])
        self.assertEqual(body["image"], "https://neomorphic.io/favicon.svg")
        self.assertFalse(body["x402Support"])
        self.assertTrue(body["active"])
        self.assertEqual(body["registrations"], [])
        self.assertNotIn("supportedTrust", body)
        dumped = json.dumps(body)
        self.assertNotIn("agentId", dumped)
        self.assertNotIn("wallet", dumped.lower())
        services = {row["name"]: row for row in body["services"]}
        self.assertEqual(services["A2A"]["version"], "1.0")
        self.assertTrue(services["A2A"]["endpoint"].endswith("/.well-known/agent-card.json"))
        self.assertTrue(services["MCP"]["endpoint"].endswith("/mcp"))
        self.assertTrue(services["web"]["endpoint"].endswith("/llms.txt"))
        self.assertEqual(
            services["NANDA"]["endpoint"],
            "https://api.nandaindex.org/api/v1/resolve?locator=urn%3Aair%3Aneomorphic.io%3Aagent%3Aneomorphic",
        )
        foreign = httpx.get(
            f"{ORIGIN}/.well-known/agent-registration.json",
            headers={"Host": "evil.example"},
            timeout=3,
        )
        self.assertNotIn("evil.example", json.dumps(foreign.json()))
        llms = httpx.get(f"{ORIGIN}/llms.txt", timeout=3).text
        self.assertIn("Get the parts kit", llms)
        self.assertIn("/v1/kit", llms)
        self.assertIn("get_parts_kit", llms)
        self.assertIn("https://github.com/epistemedeus/parts-desk", llms)
        self.assertIn("53faa117e90f2e02e37f9b664c026783ee35dc8732ad500e9b3c694adc217a3b", llms)
        self.assertIn("contact@neomorphic.io", llms)
        self.assertNotIn("\u2014", llms)
        self.assertNotIn("\u2013", llms)

    def test_kit_usage_distinct_from_catalog(self) -> None:
        before = httpx.get(f"{ORIGIN}/v1/usage", timeout=3).json()["completed_catalogue_lookups"]
        httpx.get(f"{ORIGIN}/v1/kit", timeout=3)
        asyncio.run(_sdk_roundtrip("Get the parts kit"))
        asyncio.run(_mcp_call("get_parts_kit", {}))
        httpx.get(f"{ORIGIN}/v1/kit", headers={"X-Pilot-Traffic": "internal-qa"}, timeout=3)
        after = httpx.get(f"{ORIGIN}/v1/usage", timeout=3).json()["completed_catalogue_lookups"]
        self.assertEqual(after, before)


if __name__ == "__main__":
    unittest.main(verbosity=2)
