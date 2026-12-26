"""Parts Desk by Neomorphic. Headless public records for SO101 and OpenArm."""

from __future__ import annotations

import json
import os
import threading
from contextlib import asynccontextmanager
from contextvars import ContextVar
from typing import Any

from google.protobuf.json_format import MessageToDict
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Mount, Route
from starlette.types import ASGIApp, Receive, Scope, Send

from a2a.helpers import get_data_parts, get_message_text, new_text_message
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.context import ServerCallContext
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks.task_store import TaskStore
from a2a.types import (
    AgentCapabilities,
    AgentCard,
    AgentInterface,
    AgentSkill,
)
from a2a.types.a2a_pb2 import ListTasksRequest, ListTasksResponse, Task
from a2a.utils.errors import UnsupportedOperationError
from mcp.server import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations

from catalog import (
    catalog_record,
    dataset_sha256,
    handle_payload,
    load_dataset,
    parse_request_text,
    part_record,
)

DEFAULT_ORIGIN = "https://parts-desk.epistemedeus.workers.dev"
AGENT_VERSION = "1.0.0"
MAX_BODY = 16384
MAX_RECORD = 65536
INTERNAL_UA = "Pilot-Internal-QA/1.0"
READ_ONLY = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False)

mcp = MCPServer("Parts Desk by Neomorphic")
_INTERNAL = ContextVar("parts_desk_internal", default=False)
_COUNTS = {"get": 0, "a2a": 0, "mcp": 0}
_COUNT_LOCK = threading.Lock()


def public_origin() -> str:
    origin = (
        os.environ.get("PARTS_DESK_ORIGIN", "").strip()
        or os.environ.get("A2A_PUBLIC_ORIGIN", "").strip()
        or DEFAULT_ORIGIN
    )
    return origin.rstrip("/")


def _host_of(origin: str) -> str:
    return origin.split("://", 1)[-1]


def offers_record() -> dict[str, Any]:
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


def usage_record() -> dict[str, Any]:
    with _COUNT_LOCK:
        counts = dict(_COUNTS)
    return {
        "ok": True,
        "dated": load_dataset().get("dated"),
        "completed_catalogue_lookups": counts,
        "unit": "completed_lookup",
        "scope": "process",
        "note": "Completed lookups since this process started, grouped by interface.",
    }


def index_record(origin: str) -> dict[str, Any]:
    data = load_dataset()
    return {
        "name": "Parts Desk by Neomorphic",
        "dated": data.get("dated"),
        "dataset_sha256": dataset_sha256(),
        "calls": [
            {"method": "GET", "url": f"{origin}/v1/parts/so101"},
            {"method": "GET", "url": f"{origin}/v1/parts/openarm"},
        ],
        "next": "Send the buyer question from either catalog to a supplier, or request a quote.",
        "a2a_card": f"{origin}/.well-known/agent-card.json",
        "a2a": f"{origin}/a2a",
        "mcp": f"{origin}/mcp",
        "offers": f"{origin}/v1/offers",
        "quote": f"{origin}/v1/offers",
    }


def build_card(origin: str | None = None) -> AgentCard:
    base = (origin or public_origin()).rstrip("/")
    skills = [
        AgentSkill(
            id="so101-parts",
            name="SO101 leader parts",
            description="Return the public SO101 C044 and C046 records, source links, and the buyer question.",
            tags=["so101", "parts", "evidence"],
            examples=["Show SO101 leader parts", '{"catalog":"so101"}'],
            input_modes=["text/plain", "application/json"],
            output_modes=["application/json", "text/plain"],
        ),
        AgentSkill(
            id="openarm-parts",
            name="OpenArm 2.0 J3 and J4 parts",
            description="Return the public OpenArm J3 and J4 records, revision torque pairs, source links, and the buyer question.",
            tags=["openarm", "parts", "evidence"],
            examples=["Show OpenArm 2.0 parts", '{"catalog":"openarm"}'],
            input_modes=["text/plain", "application/json"],
            output_modes=["application/json", "text/plain"],
        ),
        AgentSkill(
            id="part-lookup",
            name="Public part lookup",
            description="Return one public SO101 or OpenArm part record with source links and remaining uncertainty.",
            tags=["parts", "lookup"],
            examples=["ST-3215-C046", '{"part_id":"DM-J4340P-2EC"}'],
            input_modes=["text/plain", "application/json"],
            output_modes=["application/json", "text/plain"],
        ),
    ]
    return AgentCard(
        name="Parts Desk by Neomorphic",
        description=(
            "Public SO101 and OpenArm 2.0 part records with source links, "
            "preserved specification differences, and a buyer question in English and Chinese."
        ),
        version=AGENT_VERSION,
        default_input_modes=["text/plain", "application/json"],
        default_output_modes=["application/json", "text/plain"],
        capabilities=AgentCapabilities(streaming=False, push_notifications=False),
        supported_interfaces=[
            AgentInterface(
                protocol_binding="JSONRPC",
                url=f"{base}/a2a",
                protocol_version="1.0",
            )
        ],
        skills=skills,
    )


def card_dict(origin: str | None = None) -> dict[str, Any]:
    return MessageToDict(build_card(origin), preserving_proto_field_name=False)


def _payload_from_message(message: Any) -> dict[str, Any]:
    data_parts = get_data_parts(getattr(message, "parts", []) or [])
    if data_parts and isinstance(data_parts[0], dict):
        return data_parts[0]
    text = get_message_text(message) if message is not None else ""
    return parse_request_text(text)


def _record_text(result: dict[str, Any]) -> str:
    body = json.dumps(result, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    if len(body.encode("utf-8")) > MAX_RECORD:
        body = json.dumps(
            {
                "ok": False,
                "error": "record_too_large",
                "reason": "The public record exceeded the response size bound.",
            },
            sort_keys=True,
            separators=(",", ":"),
        )
    return body


def _count(mode: str, result: dict[str, Any]) -> None:
    if _INTERNAL.get() or not result.get("ok"):
        return
    if not (result.get("catalog") or result.get("part_id")):
        return
    with _COUNT_LOCK:
        _COUNTS[mode] = _COUNTS.get(mode, 0) + 1


class NullTaskStore(TaskStore):
    """Public read endpoint keeps no task history."""

    async def save(self, task: Task, context: ServerCallContext) -> None:
        return None

    async def get(self, task_id: str, context: ServerCallContext) -> Task | None:
        return None

    async def list(self, params: ListTasksRequest, context: ServerCallContext) -> ListTasksResponse:
        return ListTasksResponse()

    async def delete(self, task_id: str, context: ServerCallContext) -> None:
        return None


class StatelessReadHandler(DefaultRequestHandler):
    async def on_get_task(self, params, context):  # type: ignore[no-untyped-def]
        raise UnsupportedOperationError(message="Task retrieval is not supported.")

    async def on_list_tasks(self, params, context):  # type: ignore[no-untyped-def]
        raise UnsupportedOperationError(message="Task listing is not supported.")

    async def on_cancel_task(self, params, context):  # type: ignore[no-untyped-def]
        raise UnsupportedOperationError(message="Cancel is not supported.")

    async def on_subscribe_to_task(self, params, context):  # type: ignore[no-untyped-def]
        raise UnsupportedOperationError(message="Task subscription is not supported.")

    async def on_create_task_push_notification_config(self, params, context):  # type: ignore[no-untyped-def]
        raise UnsupportedOperationError(message="Push notifications are not supported.")

    async def on_get_task_push_notification_config(self, params, context):  # type: ignore[no-untyped-def]
        raise UnsupportedOperationError(message="Push notifications are not supported.")

    async def on_list_task_push_notification_configs(self, params, context):  # type: ignore[no-untyped-def]
        raise UnsupportedOperationError(message="Push notifications are not supported.")

    async def on_delete_task_push_notification_config(self, params, context):  # type: ignore[no-untyped-def]
        raise UnsupportedOperationError(message="Push notifications are not supported.")


class PartsDeskExecutor(AgentExecutor):
    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        payload = _payload_from_message(context.message)
        result = handle_payload(payload if isinstance(payload, dict) else {})
        _count("a2a", result)
        await event_queue.enqueue_event(
            new_text_message(_record_text(result), media_type="application/json")
        )

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        raise UnsupportedOperationError(message="Cancel is not supported.")


@mcp.tool(annotations=READ_ONLY)
def get_catalog(catalog: str) -> dict[str, Any]:
    """Return the public SO101 or OpenArm catalog with source links."""
    result = handle_payload({"catalog": catalog})
    _count("mcp", result)
    return result


@mcp.tool(annotations=READ_ONLY)
def get_part(part_id: str) -> dict[str, Any]:
    """Return one public SO101 or OpenArm part record."""
    result = handle_payload({"part_id": part_id})
    _count("mcp", result)
    return result


def _json(data: dict[str, Any], status: int = 200) -> JSONResponse:
    raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
    if len(raw) > MAX_RECORD:
        return JSONResponse(
            {"ok": False, "error": "record_too_large", "reason": "The public record exceeded the response size bound."},
            status_code=500,
        )
    return JSONResponse(data, status_code=status)


def _mark_internal(request: Request) -> None:
    ua = request.headers.get("user-agent", "")
    traffic = request.headers.get("x-pilot-traffic", "")
    _INTERNAL.set(ua == INTERNAL_UA or traffic.lower() == "internal-qa")


async def homepage(request: Request) -> Response:
    return _json(index_record(public_origin()))


async def parts_so101(request: Request) -> Response:
    _mark_internal(request)
    result = catalog_record("so101")
    _count("get", result)
    return _json(result)


async def parts_openarm(request: Request) -> Response:
    _mark_internal(request)
    result = catalog_record("openarm")
    _count("get", result)
    return _json(result)


async def parts_lookup(request: Request) -> Response:
    _mark_internal(request)
    part_id = request.path_params.get("part_id", "")
    if not isinstance(part_id, str) or len(part_id) > 64:
        return _json(
            {
                "ok": False,
                "error": "invalid_input",
                "reason": "Send a catalog name or a public part identifier.",
                "examples": load_dataset().get("examples"),
            },
            status=400,
        )
    result = part_record(part_id)
    _count("get", result)
    status = 200 if result.get("ok") else 404
    return _json(result, status=status)


async def offers(request: Request) -> Response:
    return _json(offers_record())


async def usage(request: Request) -> Response:
    return _json(usage_record())


def _mcp_security() -> TransportSecuritySettings:
    hosts = {
        _host_of(public_origin()),
        _host_of(DEFAULT_ORIGIN),
        "127.0.0.1",
        "localhost",
        "[::1]",
    }
    allowed_hosts: list[str] = []
    for host in sorted(hosts):
        allowed_hosts.extend([host, f"{host}:*"])
    origins = {
        public_origin(),
        DEFAULT_ORIGIN,
        "http://127.0.0.1",
        "http://localhost",
    }
    return TransportSecuritySettings(
        allowed_hosts=allowed_hosts,
        allowed_origins=sorted(origins),
    )


class BodyLimitMiddleware:
    def __init__(self, app: ASGIApp, max_body: int = MAX_BODY) -> None:
        self.app = app
        self.max_body = max_body

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        headers = {k.decode("latin1").lower(): v.decode("latin1") for k, v in scope.get("headers") or []}
        length = headers.get("content-length")
        if length is not None:
            try:
                if int(length) > self.max_body:
                    response = JSONResponse(
                        {"ok": False, "error": "request_too_large", "reason": "Request body exceeds the public size bound."},
                        status_code=413,
                    )
                    await response(scope, receive, send)
                    return
            except ValueError:
                response = JSONResponse(
                    {"ok": False, "error": "invalid_input", "reason": "Send a catalog name or a public part identifier."},
                    status_code=400,
                )
                await response(scope, receive, send)
                return
        ua = headers.get("user-agent", "")
        traffic = headers.get("x-pilot-traffic", "")
        token = _INTERNAL.set(ua == INTERNAL_UA or traffic.lower() == "internal-qa")
        received = 0

        async def limited_receive() -> dict[str, Any]:
            nonlocal received
            message = await receive()
            if message.get("type") == "http.request":
                received += len(message.get("body") or b"")
                if received > self.max_body:
                    raise _BodyTooLarge()
            return message

        try:
            await self.app(scope, limited_receive, send)
        except _BodyTooLarge:
            response = JSONResponse(
                {"ok": False, "error": "request_too_large", "reason": "Request body exceeds the public size bound."},
                status_code=413,
            )
            await response(scope, receive, send)
        finally:
            _INTERNAL.reset(token)


class _BodyTooLarge(Exception):
    pass


def create_app(origin: str | None = None) -> Starlette:
    if origin:
        os.environ["PARTS_DESK_ORIGIN"] = origin.rstrip("/")
    card = build_card(origin or public_origin())
    handler = StatelessReadHandler(
        agent_executor=PartsDeskExecutor(),
        task_store=NullTaskStore(),
        agent_card=card,
    )
    mcp_app = mcp.streamable_http_app(
        streamable_http_path="/mcp",
        json_response=True,
        stateless_http=True,
        max_request_body_size=MAX_BODY,
        transport_security=_mcp_security(),
        host="0.0.0.0",
    )

    @asynccontextmanager
    async def lifespan(app: Starlette):
        async with mcp.session_manager.run():
            yield

    routes: list[Any] = []
    routes.extend(create_agent_card_routes(card))
    routes.extend(create_jsonrpc_routes(handler, "/a2a", enable_v0_3_compat=False))
    routes.extend(
        [
            Route("/", homepage, methods=["GET"]),
            Route("/v1/parts/so101", parts_so101, methods=["GET"]),
            Route("/v1/parts/openarm", parts_openarm, methods=["GET"]),
            Route("/v1/parts/{part_id}", parts_lookup, methods=["GET"]),
            Route("/v1/offers", offers, methods=["GET"]),
            Route("/v1/usage", usage, methods=["GET"]),
        ]
    )
    routes.append(Mount("/", app=mcp_app))
    app = Starlette(routes=routes, lifespan=lifespan)
    app.add_middleware(BodyLimitMiddleware, max_body=MAX_BODY)
    return app


app = create_app()


def main() -> None:
    import uvicorn

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "7860")),
        log_level="warning",
        access_log=False,
    )


if __name__ == "__main__":
    main()
