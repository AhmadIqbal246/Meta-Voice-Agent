from django.utils import timezone

from social.graph import GraphAPIError, graph_post
from social.models import Conversation, Message
from social.services import SocialServiceError


def send_messenger_text(user, conversation_id, text, *, is_ai_generated=False):
    body = (text or "").strip()
    if not body:
        raise SocialServiceError("Message text is required.", "validation_error")
    try:
        conversation = Conversation.objects.select_related("facebook_page").get(
            id=conversation_id,
            user=user,
            channel=Conversation.CHANNEL_MESSENGER,
        )
    except Conversation.DoesNotExist as exc:
        raise SocialServiceError("Conversation not found.", "not_found") from exc
    page = conversation.facebook_page
    if page is None or not page.page_access_token:
        raise SocialServiceError(
            "Page access token missing. Sync Pages after Connect Facebook.",
            "not_connected",
        )
    payload = {
        "recipient": {"id": conversation.participant_id},
        "messaging_type": "RESPONSE",
        "message": {"text": body},
    }
    try:
        result = graph_post(f"{page.page_id}/messages", page.page_access_token, payload)
    except GraphAPIError as exc:
        raise SocialServiceError(str(exc), "send_failed") from exc
    provider_id = str(result.get("message_id") or "")
    message = Message.objects.create(
        conversation=conversation,
        direction=Message.DIRECTION_OUTBOUND,
        text=body,
        provider_message_id=provider_id,
        status=Message.STATUS_SENT,
        raw_data=result if isinstance(result, dict) else {"result": result},
        is_ai_generated=is_ai_generated,
    )
    conversation.last_message_text = body
    conversation.last_message_at = timezone.now()
    conversation.save(update_fields=["last_message_text", "last_message_at", "updated_at"])
    return message


def get_or_create_messenger_conversation(page, participant_id, participant_name=""):
    conversation, _created = Conversation.objects.get_or_create(
        user=page.user,
        facebook_page=page,
        channel=Conversation.CHANNEL_MESSENGER,
        participant_id=str(participant_id),
        defaults={"participant_name": participant_name or ""},
    )
    if participant_name and conversation.participant_name != participant_name:
        conversation.participant_name = participant_name
        conversation.save(update_fields=["participant_name", "updated_at"])
    return conversation


def store_messenger_message(conversation, *, direction, text, provider_message_id, status, raw_data):
    message = None
    if provider_message_id:
        message = Message.objects.filter(
            conversation=conversation,
            provider_message_id=provider_message_id,
        ).first()
    if message:
        changed = []
        if text and message.text != text:
            message.text = text
            changed.append("text")
        if status and message.status != status:
            message.status = status
            changed.append("status")
        if raw_data:
            message.raw_data = raw_data
            changed.append("raw_data")
        if changed:
            message.save(update_fields=[*changed])
    else:
        message = Message.objects.create(
            conversation=conversation,
            direction=direction,
            text=text or "",
            provider_message_id=provider_message_id or "",
            status=status,
            raw_data=raw_data or {},
        )
    preview = text or message.text or conversation.last_message_text
    conversation.last_message_text = preview
    conversation.last_message_at = timezone.now()
    conversation.save(update_fields=["last_message_text", "last_message_at", "updated_at"])
    return message


def apply_messenger_status(page, participant_id, provider_ids, status):
    if not provider_ids:
        return 0
    conversations = Conversation.objects.filter(
        facebook_page=page,
        channel=Conversation.CHANNEL_MESSENGER,
        participant_id=str(participant_id),
    )
    updated = Message.objects.filter(
        conversation__in=conversations,
        provider_message_id__in=[str(item) for item in provider_ids if item],
    ).update(status=status)
    return updated
