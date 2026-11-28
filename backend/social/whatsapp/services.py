"""WhatsApp Cloud API: conversation storage and text sending."""

from django.conf import settings
from django.utils import timezone

from social.graph import GraphAPIError, graph_post
from social.models import Conversation, FacebookAccount, Message
from social.services import SocialServiceError

MAX_WHATSAPP_TEXT_CHARS = 4096

WHATSAPP_STATUS_MAP = {
    "sent": Message.STATUS_SENT,
    "delivered": Message.STATUS_DELIVERED,
    "read": Message.STATUS_READ,
    "failed": Message.STATUS_FAILED,
}


def get_or_create_whatsapp_conversation(phone, wa_id, participant_name=""):
    conversation, _created = Conversation.objects.get_or_create(
        user=phone.user,
        whatsapp_phone_number=phone,
        channel=Conversation.CHANNEL_WHATSAPP,
        participant_id=str(wa_id),
        defaults={"participant_name": participant_name or ""},
    )
    if participant_name and conversation.participant_name != participant_name:
        conversation.participant_name = participant_name
        conversation.save(update_fields=["participant_name", "updated_at"])
    return conversation


def store_inbound_whatsapp_message(conversation, *, provider_message_id, text, raw_data):
    """Store an inbound message once. Returns ``(message, created)``."""
    if provider_message_id:
        existing = Message.objects.filter(
            conversation=conversation,
            provider_message_id=provider_message_id,
        ).first()
        if existing:
            return existing, False
    message = Message.objects.create(
        conversation=conversation,
        direction=Message.DIRECTION_INBOUND,
        text=text or "",
        provider_message_id=provider_message_id or "",
        status=Message.STATUS_RECEIVED,
        raw_data=raw_data or {},
    )
    _touch_conversation(conversation, text)
    return message, True


def apply_whatsapp_status(phone, provider_message_id, whatsapp_status):
    status = WHATSAPP_STATUS_MAP.get(str(whatsapp_status or "").lower())
    if not status or not provider_message_id:
        return 0
    return Message.objects.filter(
        conversation__whatsapp_phone_number=phone,
        direction=Message.DIRECTION_OUTBOUND,
        provider_message_id=str(provider_message_id),
    ).update(status=status)


def send_whatsapp_text(conversation, text, *, is_ai_generated=False):
    body = (text or "").strip()[:MAX_WHATSAPP_TEXT_CHARS]
    if not body:
        raise SocialServiceError("Message text is required.", "validation_error")
    if conversation.channel != Conversation.CHANNEL_WHATSAPP or not conversation.whatsapp_phone_number:
        raise SocialServiceError("Not a WhatsApp conversation.", "validation_error")
    phone = conversation.whatsapp_phone_number
    access_token = _access_token_for(phone)
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": conversation.participant_id,
        "type": "text",
        "text": {"preview_url": False, "body": body},
    }
    try:
        result = graph_post(f"{phone.phone_number_id}/messages", access_token, payload)
    except GraphAPIError as exc:
        raise SocialServiceError(str(exc), "send_failed") from exc

    provider_id = ""
    if isinstance(result, dict):
        messages = result.get("messages") or []
        if messages and isinstance(messages[0], dict):
            provider_id = str(messages[0].get("id") or "")
    message = Message.objects.create(
        conversation=conversation,
        direction=Message.DIRECTION_OUTBOUND,
        text=body,
        provider_message_id=provider_id,
        status=Message.STATUS_SENT,
        raw_data=result if isinstance(result, dict) else {"result": result},
        is_ai_generated=is_ai_generated,
    )
    _touch_conversation(conversation, body)
    return message


def _access_token_for(phone):
    token = (settings.WHATSAPP_ACCESS_TOKEN or "").strip()
    if token:
        return token
    account = FacebookAccount.objects.filter(user_id=phone.user_id).first()
    if account and account.access_token:
        return account.access_token
    raise SocialServiceError(
        "No WhatsApp access token. Set WHATSAPP_ACCESS_TOKEN or reconnect Facebook.",
        "not_connected",
    )


def _touch_conversation(conversation, text):
    conversation.last_message_text = text or conversation.last_message_text
    conversation.last_message_at = timezone.now()
    conversation.save(update_fields=["last_message_text", "last_message_at", "updated_at"])
