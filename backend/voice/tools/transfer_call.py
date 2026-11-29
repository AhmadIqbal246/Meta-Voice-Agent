"""Tool 3: Transfer Call: hand the caller over to a human.

The web agent has no phone line, so the transfer is delivered to the browser as
the human support number from ``HUMAN_TRANSFER_NUMBER`` in ``.env``.
"""

from google.genai import types

from voice.tools.base import ACTION_TRANSFER_CALL, ToolContext, ToolResult

NAME = "transfer_call"

DECLARATION = types.FunctionDeclaration(
    name=NAME,
    description=(
        "Transfer the caller to a human team member. Use when the caller asks to speak with "
        "a human, a real person, a manager, a supervisor or an agent. Tell the caller you "
        "are connecting them before calling this."
    ),
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "reason": types.Schema(
                type=types.Type.STRING,
                description="Brief reason, e.g. 'caller asked for a manager'.",
            ),
        },
    ),
)


async def handle(args, context: ToolContext) -> ToolResult:
    if not context.transfer_number:
        return ToolResult(
            {
                "error": "Transfer is not available right now. Apologise and offer to "
                "keep helping."
            }
        )
    return ToolResult({"status": "transferring"}, action=ACTION_TRANSFER_CALL)
