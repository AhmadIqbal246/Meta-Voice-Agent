from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from social.models import Conversation, FacebookAccount, FacebookPage, Message, WebhookEvent


@override_settings(
    META_WEBHOOK_VERIFY_TOKEN="test-verify-token",
    META_APP_SECRET="",
    FACEBOOK_MESSENGER_APP_SECRET="",
    FACEBOOK_GRAPH_VERSION="v25.0",
)
class MessengerMessagingTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username="messenger-user", password="pass12345")
        self.token = Token.objects.create(user=self.user)
        self.account = FacebookAccount.objects.create(
            user=self.user,
            facebook_user_id="fb-user-1",
            name="Tester",
            access_token="user-token",
        )
        self.page = FacebookPage.objects.create(
            user=self.user,
            facebook_account=self.account,
            page_id="page-1",
            name="Demo Page",
            page_access_token="page-token",
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")

    def test_page_webhook_creates_conversation_and_message(self):
        payload = {
            "object": "page",
            "entry": [
                {
                    "id": "page-1",
                    "messaging": [
                        {
                            "sender": {"id": "psid-1"},
                            "recipient": {"id": "page-1"},
                            "timestamp": 1,
                            "message": {"mid": "m-1", "text": "hello page"},
                        }
                    ],
                }
            ],
        }
        response = self.client.post("/api/social/webhooks/meta", payload, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(WebhookEvent.objects.count(), 1)
        conversation = Conversation.objects.get(user=self.user, participant_id="psid-1")
        message = Message.objects.get(conversation=conversation)
        self.assertEqual(message.direction, Message.DIRECTION_INBOUND)
        self.assertEqual(message.text, "hello page")

    @patch("social.messaging.services.graph_post")
    def test_send_messenger_reply(self, graph_post):
        graph_post.return_value = {"message_id": "mid-out-1"}
        conversation = Conversation.objects.create(
            user=self.user,
            facebook_page=self.page,
            channel=Conversation.CHANNEL_MESSENGER,
            participant_id="psid-1",
        )
        response = self.client.post(
            f"/api/social/messenger/conversations/{conversation.id}/messages",
            {"text": "reply from desk"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["text"], "reply from desk")
        self.assertEqual(response.data["direction"], Message.DIRECTION_OUTBOUND)
        graph_post.assert_called_once()
        message = Message.objects.get(provider_message_id="mid-out-1")
        self.assertEqual(message.text, "reply from desk")

    def test_conversations_require_auth_and_filter_by_page(self):
        Conversation.objects.create(
            user=self.user,
            facebook_page=self.page,
            channel=Conversation.CHANNEL_MESSENGER,
            participant_id="psid-1",
            last_message_text="hi",
        )
        anon = APIClient()
        denied = anon.get("/api/social/messenger/conversations")
        self.assertEqual(denied.status_code, 401)
        response = self.client.get("/api/social/messenger/conversations", {"page_id": "page-1"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["participant_id"], "psid-1")
