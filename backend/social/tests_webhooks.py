from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from social.models import WebhookEvent


@override_settings(
    META_WEBHOOK_VERIFY_TOKEN="test-verify-token",
    META_APP_SECRET="",
    FACEBOOK_MESSENGER_APP_SECRET="",
)
class MetaWebhookTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_verify_challenge_success(self):
        response = self.client.get(
            "/api/social/webhooks/meta",
            {
                "hub.mode": "subscribe",
                "hub.verify_token": "test-verify-token",
                "hub.challenge": "123456",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.decode(), "123456")

    def test_verify_challenge_rejects_bad_token(self):
        response = self.client.get(
            "/api/social/webhooks/meta",
            {
                "hub.mode": "subscribe",
                "hub.verify_token": "wrong",
                "hub.challenge": "123456",
            },
        )
        self.assertEqual(response.status_code, 403)

    def test_page_message_webhook_is_stored(self):
        payload = {
            "object": "page",
            "entry": [
                {
                    "id": "page-1",
                    "messaging": [
                        {
                            "sender": {"id": "user-1"},
                            "recipient": {"id": "page-1"},
                            "timestamp": 1,
                            "message": {"mid": "m-1", "text": "hello"},
                        }
                    ],
                }
            ],
        }
        response = self.client.post("/api/social/webhooks/meta", payload, format="json")
        self.assertEqual(response.status_code, 200)
        event = WebhookEvent.objects.get()
        self.assertEqual(event.object_type, "page")
        self.assertEqual(event.event_kind, "message")
        self.assertEqual(event.sender_id, "user-1")
        self.assertEqual(event.message_text, "hello")

    def test_whatsapp_message_webhook_is_stored(self):
        payload = {
            "object": "whatsapp_business_account",
            "entry": [
                {
                    "id": "waba-1",
                    "changes": [
                        {
                            "field": "messages",
                            "value": {
                                "messages": [
                                    {
                                        "from": "923150401307",
                                        "id": "wamid.1",
                                        "timestamp": "1",
                                        "type": "text",
                                        "text": {"body": "hi whatsapp"},
                                    }
                                ]
                            },
                        }
                    ],
                }
            ],
        }
        response = self.client.post("/api/social/webhooks/meta", payload, format="json")
        self.assertEqual(response.status_code, 200)
        event = WebhookEvent.objects.get()
        self.assertEqual(event.object_type, "whatsapp_business_account")
        self.assertEqual(event.event_kind, "message")
        self.assertEqual(event.message_text, "hi whatsapp")

    def test_events_list_requires_auth(self):
        response = self.client.get("/api/social/webhooks/events")
        self.assertEqual(response.status_code, 401)
        user = User.objects.create_user(username="hookuser", password="pass12345")
        token = Token.objects.create(user=user)
        WebhookEvent.objects.create(
            object_type="page",
            event_kind="message",
            message_text="stored",
            payload={},
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        response = self.client.get("/api/social/webhooks/events")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["message_text"], "stored")
