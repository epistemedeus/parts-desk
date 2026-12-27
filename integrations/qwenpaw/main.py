"""QwenPaw SDK plugin: offline public-label and quoted-line check."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

from qwenpaw.plugins import PluginContext
from qwenpaw.plugins.tools import ToolContext, ToolResult, ToolSpec

HERE = Path(__file__).resolve().parent


def _load_sibling(module_name: str, filename: str):
    spec = importlib.util.spec_from_file_location(module_name, HERE / filename)
    if spec is None or spec.loader is None:
        raise ImportError(f"missing sibling module {filename}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


quote_check = _load_sibling("parts_desk_qwenpaw_quote_check", "quote_check.py")

LINE_SCHEMA = {
    "type": "object",
    "properties": {
        "label": {"type": "string"},
        "quoted_sku": {"type": "string"},
        "sku": {"type": "string"},
        "joint": {"type": "string"},
        "target_joint": {"type": "string"},
        "revision": {"type": "string"},
        "ratio": {"type": "string"},
    },
    "additionalProperties": False,
}


async def check_quoted_part(call: ToolContext, arguments: dict) -> ToolResult:
    result = quote_check.check_quoted_part(arguments)
    text = json.dumps(result, ensure_ascii=False, indent=2)
    return ToolResult.text(text, is_error=not bool(result.get("ok", False)))


class Plugin:
    def register(self, context: PluginContext) -> None:
        context.register_tool(
            ToolSpec(
                name="check_quoted_part",
                description=(
                    "Check a public SO101 or OpenArm 2.0 label or quote line. "
                    "Returns the next decision and one supplier question in English "
                    "and Simplified Chinese. "
                    "核对公开型号或报价行，返回下一步决定和一条中英文供应商问句。"
                ),
                input_schema={
                    "type": "object",
                    "properties": {
                        "label": {
                            "type": "string",
                            "description": "Public part label, catalog name, J3 or J4.",
                        },
                        "quoted_sku": {"type": "string"},
                        "joint": {"type": "string"},
                        "target_joint": {"type": "string"},
                        "revision": {"type": "string"},
                        "ratio": {"type": "string"},
                        "lines": {
                            "type": "array",
                            "items": LINE_SCHEMA,
                            "maxItems": 8,
                        },
                    },
                    "additionalProperties": False,
                },
                handler=check_quoted_part,
                enabled=True,
                tool_type="internal",
            )
        )


plugin = Plugin()
