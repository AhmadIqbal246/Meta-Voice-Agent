"""Automatic AI replies for inbound Messenger and WhatsApp messages."""

import logging

from django.conf import settings

from ai.services.answer_service import ROLE_ASSISTANT, ROLE_USER, answer_question
from ai.services.business_service import get_business_name
from common.background import run_in_background

logger = logging.getLogger(__name__)


def schedule_ai_reply(message_id):
    """Queue an AI reply for an inbound message (returns immediately)."""
    run_in_background(reply_to_inbound_message, message_id, task_name=f"ai-reply-{message_id}")


def reply_to_inbound_message(message_id):
    from social.models import Message

    # Atomic claim: only one worker may reply to a message, even if Meta
    # redelivers the webhook or the same Page is connected twice.
    claimed = Message.objects.filter(
        id=message_id,
        direction=Message.DIRECTION_INBOUND,
        ai_reply_status=Message.AI_REPLY_NONE,
    ).update(ai_reply_status=Message.AI_REPLY_PROCESSING)
    if not claimed:
        return

    try:
        outcome = _reply(message_id)
    except Exception:
        logger.exception("AI reply for message %s failed unexpectedly", message_id)
        outcome = Message.AI_REPLY_FAILED
    Message.objects.filter(id=message_id).update(ai_reply_status=outcome)


def _reply(message_id):
    from knowledge.services.document_service import user_has_ready_documents
    from social.messaging.services import send_messenger_text
    from social.models import Conversation, Message
    from social.services import SocialServiceError
    from social.whatsapp.services import send_whatsapp_text

    message = Message.objects.select_related(
        "conversation__user",
        "conversation__facebook_page",
        "conversation__whatsapp_phone_number",
    ).get(id=message_id)
    conversation = message.conversation
    question = (message.text or "").strip()

    if not question:
        return Message.AI_REPLY_SKIPPED
    if not user_has_ready_documents(conversation.user_id):
        logger.info("Skipping AI reply: user %s has no ready documents", conversation.user_id)
        return Message.AI_REPLY_SKIPPED

    result = answer_question(
        user_id=conversation.user_id,
        question=question,
        history=_history_before(conversation, message),
        business_name=_business_name(conversation),
    )

    try:
        if conversation.channel == Conversation.CHANNEL_MESSENGER:
            send_messenger_text(
                conversation.user,
                conversation.id,
                result.text,
                is_ai_generated=True,
            )
        elif conversation.channel == Conversation.CHANNEL_WHATSAPP:
            send_whatsapp_text(conversation, result.text, is_ai_generated=True)
        else:
            return Message.AI_REPLY_SKIPPED
    except SocialServiceError as exc:
        logger.warning(
            "Could not send AI reply for message %s (%s): %s", message_id, exc.code, exc
        )
        return Message.AI_REPLY_FAILED
    return Message.AI_REPLY_SENT


def _history_before(conversation, message):
    from social.models import Message

    limit = settings.RAG_HISTORY_MESSAGES
    if limit <= 0:
        return []
    previous = (
        Message.objects.filter(conversation=conversation, id__lt=message.id)
        .exclude(text="")
        .order_by("-id")[:limit]
    )
    return [
        {
            "role": ROLE_USER if item.direction == Message.DIRECTION_INBOUND else ROLE_ASSISTANT,
            "text": item.text,
        }
        for item in reversed(list(previous))
    ]


def _business_name(conversation):
    if conversation.facebook_page and conversation.facebook_page.name:
        return conversation.facebook_page.name
    phone = conversation.whatsapp_phone_number
    if phone and phone.verified_name:
        return phone.verified_name
    return get_business_name(conversation.user_id)
