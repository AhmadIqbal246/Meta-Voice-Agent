from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from ai.services.answer_service import AnswerResult
from knowledge.models import Document
from social.graph import GraphAPIError
from social.models import (
    BusinessPortfolio,
    Conversation,
    FacebookAccount,
    FacebookPage,
    Message,
    WhatsAppPhoneNumber,
)

WEBHOOK_URL = "/api/social/webhooks/meta"


def messenger_payload(mid="m-1", text="When do you open?", echo=False):
    message = {"mid": mid, "text": text}
    sender, recipient = ("psid-1", "page-1")
    if echo:
        message["is_echo"] = True
        sender, recipient = recipient, sender
    return {
        "object": "page",
        "entry": [
            {
                "id": "page-1",
                "messaging": [
                    {"sender": {"id": sender}, "recipient": {"id": recipient}, "timestamp": 1, "message": message}
                ],
            }
        ],
    }


def whatsapp_payload(wamid="wamid.1", text="Do you deliver?", message_type="text"):
    message = {"from": "15550001111", "id": wamid, "timestamp": "1", "type": message_type}
    if message_type == "text":
        message["text"] = {"body": text}
    return {
        "object": "whatsapp_business_account",
        "entry": [
            {
                "id": "waba-1",
                "changes": [
                    {
                        "field": "messages",
                        "value": {
                            "messaging_product": "whatsapp",
                            "metadata": {"display_phone_number": "15550000000", "phone_number_id": "pn-1"},
                            "contacts": [{"wa_id": "15550001111", "profile": {"name": "Ali"}}],
                            "messages": [message],
                        },
                    }
                ],
            }
        ],
    }


@override_settings(
    BACKGROUND_TASKS_SYNC=True,
    META_APP_SECRET="",
    FACEBOOK_MESSENGER_APP_SECRET="",
    WHATSAPP_ACCESS_TOKEN="",
)
@patch("ai.services.auto_reply_service.answer_question")
class AutoReplyTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username="biz", password="pass12345")
        self.account = FacebookAccount.objects.create(
            user=self.user, facebook_user_id="fb-1", access_token="user-token"
        )
        self.page = FacebookPage.objects.create(
            user=self.user,
            facebook_account=self.account,
            page_id="page-1",
            name="Cafe Page",
            page_access_token="page-token",
        )
        business = BusinessPortfolio.objects.create(
            user=self.user, facebook_account=self.account, business_id="b-1"
        )
        self.phone = WhatsAppPhoneNumber.objects.create(
            user=self.user,
            business=business,
            waba_id="waba-1",
            phone_number_id="pn-1",
            verified_name="Cafe WA",
        )
        Document.objects.create(
            user=self.user, file="kb/x.txt", filename="x.txt", status=Document.STATUS_READY, chunk_count=1
        )

    # ------------------------------------------------------------ Messenger

    @patch("social.messaging.services.graph_post", return_value={"message_id": "m-out-1"})
    def test_messenger_inbound_gets_ai_reply(self, graph_post, answer):
        answer.return_value = AnswerResult(text="We open at 9am.", sources=["x.txt"])
        response = self.client.post(WEBHOOK_URL, messenger_payload(), format="json")
        self.assertEqual(response.status_code, 200)

        path, token, payload = graph_post.call_args.args
        self.assertEqual(path, "page-1/messages")
        self.assertEqual(token, "page-token")
        self.assertEqual(payload["message"]["text"], "We open at 9am.")
        self.assertEqual(answer.call_args.kwargs["business_name"], "Cafe Page")
        self.assertEqual(answer.call_args.kwargs["user_id"], self.user.id)

        outbound = Message.objects.get(direction=Message.DIRECTION_OUTBOUND)
        self.assertTrue(outbound.is_ai_generated)
        inbound = Message.objects.get(direction=Message.DIRECTION_INBOUND)
        self.assertEqual(inbound.ai_reply_status, Message.AI_REPLY_SENT)

    @patch("social.messaging.services.graph_post", return_value={"message_id": "m-out-1"})
    def test_redelivered_webhook_does_not_reply_twice(self, graph_post, answer):
        answer.return_value = AnswerResult(text="Hi!")
        self.client.post(WEBHOOK_URL, messenger_payload(), format="json")
        self.client.post(WEBHOOK_URL, messenger_payload(), format="json")
        self.assertEqual(graph_post.call_count, 1)

    @patch("social.messaging.services.graph_post")
    def test_echo_does_not_trigger_reply(self, graph_post, answer):
        self.client.post(WEBHOOK_URL, messenger_payload(echo=True), format="json")
        answer.assert_not_called()
        graph_post.assert_not_called()

    @patch("social.messaging.services.graph_post")
    def test_no_ready_documents_skips_reply(self, graph_post, answer):
        Document.objects.all().delete()
        self.client.post(WEBHOOK_URL, messenger_payload(), format="json")
        answer.assert_not_called()
        graph_post.assert_not_called()
        inbound = Message.objects.get(direction=Message.DIRECTION_INBOUND)
        self.assertEqual(inbound.ai_reply_status, Message.AI_REPLY_SKIPPED)

    @patch("social.messaging.services.graph_post", side_effect=GraphAPIError("boom"))
    def test_send_failure_is_recorded_and_webhook_still_ok(self, _graph_post, answer):
        answer.return_value = AnswerResult(text="Hi!")
        response = self.client.post(WEBHOOK_URL, messenger_payload(), format="json")
        self.assertEqual(response.status_code, 200)
        inbound = Message.objects.get(direction=Message.DIRECTION_INBOUND)
        self.assertEqual(inbound.ai_reply_status, Message.AI_REPLY_FAILED)

    @patch("social.messaging.services.graph_post", return_value={"message_id": "m-out-2"})
    def test_history_is_passed_to_answer(self, _graph_post, answer):
        answer.return_value = AnswerResult(text="Sure.")
        self.client.post(WEBHOOK_URL, messenger_payload(mid="m-1", text="Hello"), format="json")
        self.client.post(WEBHOOK_URL, messenger_payload(mid="m-2", text="Prices?"), format="json")
        history = answer.call_args.kwargs["history"]
        self.assertEqual(history, [{"role": "user", "text": "Hello"}, {"role": "assistant", "text": "Sure."}])

    # ------------------------------------------------------------ WhatsApp

    @patch("social.whatsapp.services.graph_post", return_value={"messages": [{"id": "wamid.out"}]})
    def test_whatsapp_inbound_is_stored_and_replied(self, graph_post, answer):
        answer.return_value = AnswerResult(text="Yes, we deliver.")
        response = self.client.post(WEBHOOK_URL, whatsapp_payload(), format="json")
        self.assertEqual(response.status_code, 200)

        conversation = Conversation.objects.get(channel=Conversation.CHANNEL_WHATSAPP)
        self.assertEqual(conversation.participant_id, "15550001111")
        self.assertEqual(conversation.participant_name, "Ali")
        self.assertEqual(conversation.whatsapp_phone_number, self.phone)

        path, token, payload = graph_post.call_args.args
        self.assertEqual(path, "pn-1/messages")
        self.assertEqual(token, "user-token")
        self.assertEqual(payload["to"], "15550001111")
        self.assertEqual(payload["text"]["body"], "Yes, we deliver.")
        outbound = Message.objects.get(conversation=conversation, direction=Message.DIRECTION_OUTBOUND)
        self.assertEqual(outbound.provider_message_id, "wamid.out")
        self.assertTrue(outbound.is_ai_generated)

    @patch("social.whatsapp.services.graph_post", return_value={"messages": [{"id": "wamid.out"}]})
    def test_whatsapp_status_updates_outbound(self, _graph_post, answer):
        answer.return_value = AnswerResult(text="Yes.")
        self.client.post(WEBHOOK_URL, whatsapp_payload(), format="json")
        status_payload = whatsapp_payload()
        value = status_payload["entry"][0]["changes"][0]["value"]
        value.pop("messages")
        value["statuses"] = [{"id": "wamid.out", "status": "read", "recipient_id": "15550001111"}]
        self.client.post(WEBHOOK_URL, status_payload, format="json")
        outbound = Message.objects.get(direction=Message.DIRECTION_OUTBOUND)
        self.assertEqual(outbound.status, Message.STATUS_READ)

    @patch("social.whatsapp.services.graph_post")
    def test_whatsapp_duplicate_and_non_text_do_not_reply(self, graph_post, answer):
        graph_post.return_value = {"messages": [{"id": "wamid.out"}]}
        answer.return_value = AnswerResult(text="Yes.")
        self.client.post(WEBHOOK_URL, whatsapp_payload(), format="json")
        self.client.post(WEBHOOK_URL, whatsapp_payload(), format="json")
        self.client.post(WEBHOOK_URL, whatsapp_payload(wamid="wamid.2", message_type="image"), format="json")
        self.assertEqual(graph_post.call_count, 1)
