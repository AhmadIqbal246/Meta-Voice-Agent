from ai.services.auto_reply_service import schedule_ai_reply
from social.messaging.services import (
    apply_messenger_status,
    get_or_create_messenger_conversation,
    store_messenger_message,
)
from social.models import FacebookPage, Message


def persist_page_messaging_events(entry_id, messaging):
    pages = list(FacebookPage.objects.filter(page_id=str(entry_id)).select_related("user"))
    if not pages:
        return
    sender_id = str((messaging.get("sender") or {}).get("id") or "")
    recipient_id = str((messaging.get("recipient") or {}).get("id") or "")
    message = messaging.get("message") or {}
    if not isinstance(message, dict):
        message = {}
    is_echo = bool(message.get("is_echo"))
    text = message.get("text") or ""
    if messaging.get("postback"):
        text = (messaging.get("postback") or {}).get("payload") or text
    provider_id = str(message.get("mid") or "")
    if message or messaging.get("postback"):
        if is_echo:
            participant_id = recipient_id
            direction = Message.DIRECTION_OUTBOUND
            status = Message.STATUS_SENT
        else:
            participant_id = sender_id
            direction = Message.DIRECTION_INBOUND
            status = Message.STATUS_RECEIVED
        if participant_id and participant_id != str(entry_id):
            # If several users connected the same Page, the most recent sync owns AI replies.
            ai_owner = max(pages, key=lambda item: (item.synced_at, item.id))
            should_ai_reply = (
                direction == Message.DIRECTION_INBOUND
                and not messaging.get("postback")
                and bool(text.strip())
            )
            for page in pages:
                conversation = get_or_create_messenger_conversation(page, participant_id)
                stored = store_messenger_message(
                    conversation,
                    direction=direction,
                    text=text,
                    provider_message_id=provider_id,
                    status=status,
                    raw_data=messaging,
                )
                if should_ai_reply and page.id == ai_owner.id:
                    schedule_ai_reply(stored.id)
        return
    delivery = messaging.get("delivery") or {}
    if isinstance(delivery, dict) and delivery.get("mids"):
        watermark_user = sender_id if sender_id != str(entry_id) else recipient_id
        for page in pages:
            apply_messenger_status(
                page,
                watermark_user,
                delivery.get("mids") or [],
                Message.STATUS_DELIVERED,
            )
        return
    read = messaging.get("read") or {}
    if isinstance(read, dict):
        watermark_user = sender_id if sender_id != str(entry_id) else recipient_id
        for page in pages:
            conversations = page.conversations.filter(
                channel="messenger",
                participant_id=str(watermark_user),
            )
            Message.objects.filter(
                conversation__in=conversations,
                direction=Message.DIRECTION_OUTBOUND,
            ).exclude(status=Message.STATUS_FAILED).update(status=Message.STATUS_READ)
