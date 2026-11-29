"""Tool 2: End Call: politely finish the conversation."""

from google.genai import types

from voice.tools.base import ACTION_END_CALL, ToolContext, ToolResult

NAME = "end_call"

DECLARATION = types.FunctionDeclaration(
    name=NAME,
    description=(
        "End the call. Use when the caller says goodbye, says that's all they need, says "
        "they will talk later, or otherwise wants to end the conversation. Say a short "
        "goodbye before calling this."
    ),
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "reason": types.Schema(
                type=types.Type.STRING,
                description="Brief reason, e.g. 'caller said goodbye'.",
            ),
        },
    ),
)


async def handle(args, context: ToolContext) -> ToolResult:
    return ToolResult({"status": "ending_call"}, action=ACTION_END_CALL)
