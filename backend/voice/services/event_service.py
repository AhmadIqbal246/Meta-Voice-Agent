"""JSON events sent from the backend to the browser over the voice WebSocket.

Binary frames carry agent audio (24 kHz PCM16 mono); everything else is one of
these JSON events.
"""

import json

EVENT_READY = "ready"
EVENT_TRANSCRIPT = "transcript"
EVENT_INTERRUPTED = "interrupted"
EVENT_TURN_COMPLETE = "turn_complete"
EVENT_TOOL = "tool"
EVENT_TRANSFER = "transfer"
EVENT_ENDED = "ended"
EVENT_ERROR = "error"

ROLE_USER = "user"
ROLE_AGENT = "agent"

TOOL_STARTED = "started"
TOOL_DONE = "done"

REASON_USER_HANGUP = "user_hangup"
REASON_AGENT_ENDED = "agent_ended"
REASON_TRANSFERRED = "transferred"
REASON_TIME_LIMIT = "time_limit"
REASON_ERROR = "error"
REASON_SESSION_CLOSED = "session_closed"


def build_event(event_type, **data):
    return json.dumps({"type": event_type, **data})
