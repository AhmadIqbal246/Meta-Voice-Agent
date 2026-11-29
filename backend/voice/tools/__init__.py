"""The voice agent's tools. Exactly three, each defined in its own module."""

import logging

from google.genai import types

from voice.tools import end_call, search_knowledge_base, transfer_call
from voice.tools.base import (
    ACTION_END_CALL,
    ACTION_TRANSFER_CALL,
    ToolContext,
    ToolResult,
)

logger = logging.getLogger(__name__)

TOOLS = {module.NAME: module for module in (search_knowledge_base, end_call, transfer_call)}

__all__ = [
    "ACTION_END_CALL",
    "ACTION_TRANSFER_CALL",
    "TOOLS",
    "ToolContext",
    "ToolResult",
    "dispatch",
    "get_tool_declarations",
]


def get_tool_declarations():
    return [types.Tool(function_declarations=[module.DECLARATION for module in TOOLS.values()])]


async def dispatch(name, args, context: ToolContext) -> ToolResult:
    module = TOOLS.get(name)
    if module is None:
        logger.warning("Model called unknown tool %s", name)
        return ToolResult({"error": f"Unknown tool '{name}'."})
    try:
        return await module.handle(dict(args or {}), context)
    except Exception:
        logger.exception("Voice tool %s failed", name)
        return ToolResult({"error": "The tool failed. Apologise briefly and continue."})
