"""Tool 1: Business Knowledge Search: searches the caller's RAG knowledge base."""

import logging

from asgiref.sync import sync_to_async
from google.genai import types

from ai.exceptions import AIServiceError
from ai.services.retrieval_service import retrieve
from voice.tools.base import ToolContext, ToolResult

logger = logging.getLogger(__name__)

NAME = "search_knowledge_base"
MAX_QUERY_CHARS = 500

DECLARATION = types.FunctionDeclaration(
    name=NAME,
    description=(
        "Search the business's knowledge base (its uploaded documents). Use this for ANY "
        "question about the business: products, services, prices, opening hours, location, "
        "policies, orders, availability, contact options, etc. Answer only from the results."
    ),
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "query": types.Schema(
                type=types.Type.STRING,
                description="A short, specific search query, e.g. 'refund policy' or "
                "'opening hours on Sunday'.",
            ),
        },
        required=["query"],
    ),
)


async def handle(args, context: ToolContext) -> ToolResult:
    query = str((args or {}).get("query") or "").strip()[:MAX_QUERY_CHARS]
    if not query:
        return ToolResult({"results": [], "note": "Empty query. Ask the caller to clarify."})
    try:
        chunks = await sync_to_async(retrieve, thread_sensitive=False)(context.user_id, query)
    except AIServiceError as exc:
        logger.warning("Voice knowledge search failed for user %s: %s", context.user_id, exc)
        return ToolResult(
            {
                "error": "The knowledge base is temporarily unavailable. Apologise briefly "
                "and offer to help with something else."
            }
        )
    if not chunks:
        return ToolResult(
            {
                "results": [],
                "note": "No relevant information found. Tell the caller politely that you "
                "don't have that information.",
            }
        )
    return ToolResult(
        {"results": [{"text": chunk.text, "source": chunk.filename} for chunk in chunks]}
    )
