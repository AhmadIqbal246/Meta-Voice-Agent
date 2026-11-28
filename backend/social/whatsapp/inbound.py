"""Persist WhatsApp webhook messages/statuses and trigger AI replies."""

import logging

from social.models import WhatsAppPhoneNumber
from social.whatsapp.services import (
    apply_whatsapp_status,
    get_or_create_whatsapp_conversation,
    store_inbound_whatsapp_message,
)

logger = logging.getLogger(__name__)


def extract_message_text(message):
    """Return the customer's text for text-like message types, else ''."""
    message_type = message.get("type")
    if message_type == "text":
        return str((message.get("text") or {}).get("body") or "").strip()
    if message_type == "button":
        return str((message.get("button") or {}).get("text") or "").strip()
    if message_type == "interactive":
        interactive = message.get("interactive") or {}
        reply = interactive.get("button_reply") or interactive.get("list_reply") or {}
        return str(reply.get("title") or "").strip()
    return ""


def persist_whatsapp_change(value):
    """Handle one ``changes[].value`` object from a WhatsApp webhook."""
    from ai.services.auto_reply_service import schedule_ai_reply

    if not isinstance(value, dict):
        return
    metadata = value.get("metadata") or {}
    phone_number_id = str(metadata.get("phone_number_id") or "")
    if not phone_number_id:
        return
    phones = list(
        WhatsAppPhoneNumber.objects.filter(phone_number_id=phone_number_id)
        .select_related("user")
        .order_by("-synced_at", "-id")
    )
    if not phones:
        logger.info("WhatsApp webhook for unknown phone_number_id %s", phone_number_id)
        return
    # If several users connected the same number, the most recent sync owns AI replies.
    ai_owner = phones[0]

    names = {}
    for contact in value.get("contacts") or []:
        if isinstance(contact, dict) and contact.get("wa_id"):
            names[str(contact["wa_id"])] = str((contact.get("profile") or {}).get("name") or "")

    for message in value.get("messages") or []:
        if not isinstance(message, dict):
            continue
        wa_id = str(message.get("from") or "")
        if not wa_id:
            continue
        text = extract_message_text(message)
        for phone in phones:
            conversation = get_or_create_whatsapp_conversation(phone, wa_id, names.get(wa_id, ""))
            stored, created = store_inbound_whatsapp_message(
                conversation,
                provider_message_id=str(message.get("id") or ""),
                text=text,
                raw_data=message,
            )
            if phone.id == ai_owner.id and created and text:
                schedule_ai_reply(stored.id)

    for status in value.get("statuses") or []:
        if not isinstance(status, dict):
            continue
        for phone in phones:
            apply_whatsapp_status(phone, status.get("id"), status.get("status"))
