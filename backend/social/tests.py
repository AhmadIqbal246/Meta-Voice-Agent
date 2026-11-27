from urllib.parse import parse_qs, urlparse
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core import signing
from django.test import TestCase, override_settings
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from social.constants import CONNECT_OAUTH_SALT, LOGIN_OAUTH_SALT
from social.models import BusinessPortfolio, FacebookAccount, FacebookPage, WhatsAppPhoneNumber


@override_settings(
    FACEBOOK_LOGIN_APP_ID="login-app",
    FACEBOOK_LOGIN_APP_SECRET="login-secret",
    FACEBOOK_LOGIN_REDIRECT_URI="http://localhost:8000/api/social/facebook/login/callback",
    FACEBOOK_CONNECT_APP_ID="connect-app",
    FACEBOOK_CONNECT_APP_SECRET="connect-secret",
    FACEBOOK_CONNECT_REDIRECT_URI="http://localhost:8000/api/social/facebook/connect/callback",
    FACEBOOK_GRAPH_VERSION="v25.0",
    FACEBOOK_WABA_ID="",
    FRONTEND_URL="http://localhost:3000",
)
class SocialApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_login_returns_facebook_dialog_url(self):
        response = self.client.get("/api/social/facebook/login")
        self.assertEqual(response.status_code, 200)
        parsed = urlparse(response.data["url"])
        query = parse_qs(parsed.query)
        self.assertEqual(parsed.netloc, "www.facebook.com")
        self.assertEqual(query["client_id"], ["login-app"])
        self.assertIn("public_profile", query["scope"][0])
        self.assertNotIn("pages_show_list", query["scope"][0])
        state = signing.loads(query["state"][0], salt=LOGIN_OAUTH_SALT, max_age=600)
        self.assertEqual(state["purpose"], "facebook_login")

    @patch("social.services.graph_get")
    def test_login_callback_creates_session_without_connect_account(self, graph_get):
        state = signing.dumps({"purpose": "facebook_login"}, salt=LOGIN_OAUTH_SALT)
        graph_get.side_effect = [
            {"access_token": "login-token", "expires_in": 3600},
            {"id": "login-1", "name": "Ada", "email": "ada@fb.com"},
        ]
        response = self.client.get(
            "/api/social/facebook/login/callback",
            {"code": "abc", "state": state},
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("/auth/callback?", response.url)
        self.assertIn("token=", response.url)
        user = User.objects.get(username="fb_login_login-1")
        self.assertFalse(FacebookAccount.objects.filter(user=user).exists())
        auth_token = Token.objects.get(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {auth_token.key}")
        me = self.client.get("/api/auth/me")
        self.assertEqual(me.status_code, 200)
        self.assertFalse(me.data["facebook_connected"])

    def test_connect_requires_auth(self):
        response = self.client.get("/api/social/facebook/connect")
        self.assertEqual(response.status_code, 401)

    def test_connect_returns_facebook_dialog_url(self):
        user = User.objects.create_user(username="fb_login_1", email="ada@example.com", password="x")
        token = Token.objects.create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        response = self.client.get("/api/social/facebook/connect")
        self.assertEqual(response.status_code, 200)
        parsed = urlparse(response.data["url"])
        query = parse_qs(parsed.query)
        self.assertEqual(query["client_id"], ["connect-app"])
        self.assertIn("pages_show_list", query["scope"][0])
        self.assertIn("pages_messaging", query["scope"][0])
        self.assertIn("pages_manage_metadata", query["scope"][0])
        self.assertIn("business_management", query["scope"][0])
        self.assertIn("whatsapp_business_management", query["scope"][0])
        state = signing.loads(query["state"][0], salt=CONNECT_OAUTH_SALT, max_age=600)
        self.assertEqual(state["user_id"], user.id)

    @patch("social.services.graph_get")
    def test_connect_callback_stores_integration_account(self, graph_get):
        user = User.objects.create_user(username="fb_login_1", email="ada@example.com", password="x")
        state = signing.dumps({"purpose": "facebook_connect", "user_id": user.id}, salt=CONNECT_OAUTH_SALT)
        graph_get.side_effect = [
            {"access_token": "connect-token", "expires_in": 3600},
            {"id": "connect-1", "name": "Ada Biz", "email": "ada@biz.com"},
        ]
        response = self.client.get(
            "/api/social/facebook/connect/callback",
            {"code": "abc", "state": state},
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("/dashboard/connect-facebook?", response.url)
        self.assertIn("connected=1", response.url)
        account = FacebookAccount.objects.get(user=user)
        self.assertEqual(account.facebook_user_id, "connect-1")
        self.assertEqual(account.access_token, "connect-token")

    @patch("social.discovery.graph_get_all")
    def test_pages_sync_stores_page_details_without_exposing_token(self, graph_get_all):
        user = User.objects.create_user(username="ada@example.com", email="ada@example.com", password="x")
        Token.objects.create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.get(user=user).key}")
        FacebookAccount.objects.create(
            user=user,
            facebook_user_id="fb-1",
            access_token="user-token",
            name="Ada",
        )

        def fake_get_all(path, access_token, fields=None, limit=100):
            if path == "me/accounts":
                return [
                    {
                        "id": "page-1",
                        "name": "Demo Page",
                        "category": "Business",
                        "access_token": "page-token",
                        "tasks": ["MANAGE", "CREATE_CONTENT"],
                    }
                ]
            return []

        graph_get_all.side_effect = fake_get_all
        response = self.client.post("/api/social/facebook/pages/sync")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data[0]["page_id"], "page-1")
        page = FacebookPage.objects.get(user=user, page_id="page-1")
        self.assertEqual(page.page_access_token, "page-token")

    @patch("social.discovery.graph_get_all")
    def test_whatsapp_sync_stores_business_and_phone_details(self, graph_get_all):
        user = User.objects.create_user(username="ada@example.com", email="ada@example.com", password="x")
        auth_token = Token.objects.create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {auth_token.key}")
        FacebookAccount.objects.create(
            user=user,
            facebook_user_id="fb-1",
            access_token="user-token",
            name="Ada",
        )

        def fake_get_all(path, access_token, fields=None, limit=100):
            if path == "me/businesses":
                return [{"id": "biz-1", "name": "Demo Business"}]
            if path == "biz-1/owned_whatsapp_business_accounts":
                return [{"id": "waba-1", "name": "Demo WABA"}]
            if path == "biz-1/client_whatsapp_business_accounts":
                return []
            if path == "waba-1/phone_numbers":
                return [
                    {
                        "id": "phone-1",
                        "display_phone_number": "+1 555 0100",
                        "verified_name": "Demo Shop",
                        "quality_rating": "GREEN",
                        "code_verification_status": "VERIFIED",
                    }
                ]
            return []

        graph_get_all.side_effect = fake_get_all
        response = self.client.post("/api/social/facebook/whatsapp/sync")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(BusinessPortfolio.objects.filter(user=user).count(), 1)
        phone = WhatsAppPhoneNumber.objects.get(user=user, phone_number_id="phone-1")
        self.assertEqual(phone.waba_id, "waba-1")
