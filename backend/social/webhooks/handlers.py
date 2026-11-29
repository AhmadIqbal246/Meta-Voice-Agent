import logging

from social.messaging.inbound import persist_page_messaging_events
from social.models import WebhookEvent
from social.webhooks.constants import OBJECT_PAGE, OBJECT_WHATSAPP
from social.whatsapp.inbound import persist_whatsapp_change

logger = logging.getLogger(__name__)


def _create_event(**kwargs):
    return WebhookEvent.objects.create(**kwargs)


def _page_messaging_kind(messaging):
    if messaging.get("message"):
        if messaging["message"].get("is_echo"):
            return "message_echo"
        return "message"
    if messaging.get("delivery"):
        return "message_delivery"
    if messaging.get("read"):
        return "message_read"
    if messaging.get("reaction"):
        return "message_reaction"
    if messaging.get("postback"):
        return "messaging_postback"
    return "page_messaging"


def persist_webhook_payload(payload):
    if not isinstance(payload, dict):
        return []
    object_type = str(payload.get("object") or "")
    created = []
    for entry in payload.get("entry") or []:
        if not isinstance(entry, dict):
            continue
        entry_id = str(entry.get("id") or "")
        if object_type == OBJECT_PAGE:
            created.extend(_persist_page_entry(entry_id, entry, payload))
        elif object_type == OBJECT_WHATSAPP:
            created.extend(_persist_whatsapp_entry(entry_id, entry, payload))
        else:
            created.append(
                _create_event(
                    object_type=object_type or "unknown",
                    entry_id=entry_id,
                    event_kind="unknown",
                    payload=payload,
                )
            )
    if not created:
        created.append(
            _create_event(
                object_type=object_type or "unknown",
                event_kind="raw",
                payload=payload,
            )
        )
    return created


def _persist_page_entry(entry_id, entry, payload):
    created = []
    for messaging in entry.get("messaging") or []:
        if not isinstance(messaging, dict):
            continue
        kind = _page_messaging_kind(messaging)
        message = messaging.get("message") or {}
        text = ""
        if isinstance(message, dict):
            text = message.get("text") or ""
        if messaging.get("postback"):
            text = (messaging.get("postback") or {}).get("payload") or text
        created.append(
            _create_event(
                object_type=OBJECT_PAGE,
                field="messages" if kind == "message" else kind,
                entry_id=entry_id,
                event_kind=kind,
                sender_id=str((messaging.get("sender") or {}).get("id") or ""),
                message_text=text,
                payload={"entry_id": entry_id, "messaging": messaging, "raw": payload},
            )
        )
        try:
            persist_page_messaging_events(entry_id, messaging)
        except Exception:
            # Never fail the webhook (Meta would retry and eventually disable it).
            logger.exception("Could not persist Messenger event for page %s", entry_id)
    for change in entry.get("changes") or []:
        if not isinstance(change, dict):
            continue
        created.append(
            _create_event(
                object_type=OBJECT_PAGE,
                field=str(change.get("field") or ""),
                entry_id=entry_id,
                event_kind=str(change.get("field") or "page_change"),
                payload={"entry_id": entry_id, "change": change, "raw": payload},
            )
        )
    return created


def _persist_whatsapp_entry(entry_id, entry, payload):
    created = []
    for change in entry.get("changes") or []:
        if not isinstance(change, dict):
            continue
        field = str(change.get("field") or "")
        value = change.get("value") or {}
        if not isinstance(value, dict):
            value = {}
        messages = value.get("messages") or []
        statuses = value.get("statuses") or []
        try:
            persist_whatsapp_change(value)
        except Exception:
            logger.exception("Could not persist WhatsApp change for entry %s", entry_id)
        for message in messages:
            if not isinstance(message, dict):
                continue
            text = ""
            body = message.get("text") or {}
            if isinstance(body, dict):
                text = body.get("body") or ""
            created.append(
                _create_event(
                    object_type=OBJECT_WHATSAPP,
                    field=field or "messages",
                    entry_id=entry_id,
                    event_kind="message",
                    sender_id=str(message.get("from") or ""),
                    message_text=text,
                    payload={"entry_id": entry_id, "message": message, "raw": payload},
                )
            )
        for status in statuses:
            if not isinstance(status, dict):
                continue
            created.append(
                _create_event(
                    object_type=OBJECT_WHATSAPP,
                    field=field or "messages",
                    entry_id=entry_id,
                    event_kind=str(status.get("status") or "status"),
                    sender_id=str(status.get("recipient_id") or ""),
                    message_text="",
                    payload={"entry_id": entry_id, "status": status, "raw": payload},
                )
            )
        if not messages and not statuses:
            created.append(
                _create_event(
                    object_type=OBJECT_WHATSAPP,
                    field=field,
                    entry_id=entry_id,
                    event_kind=field or "whatsapp_change",
                    payload={"entry_id": entry_id, "change": change, "raw": payload},
                )
            )
    return created
