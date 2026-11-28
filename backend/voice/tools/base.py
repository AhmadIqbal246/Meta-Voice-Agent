from dataclasses import dataclass, field

ACTION_END_CALL = "end_call"
ACTION_TRANSFER_CALL = "transfer_call"


@dataclass(frozen=True)
class ToolContext:
    """Per-session data a tool may need. Never contains secrets."""

    user_id: int
    transfer_number: str


@dataclass
class ToolResult:
    """``response`` goes back to the model; ``action`` tells the session what to do next."""

    response: dict = field(default_factory=dict)
    action: str | None = None
