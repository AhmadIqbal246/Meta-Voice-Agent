from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework.test import APIClient


class AuthApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_signup_login_and_me(self):
        signup = self.client.post(
            "/api/auth/signup",
            {"name": "Ada Lovelace", "email": "Ada@Example.com", "password": "strong-pass-123"},
            format="json",
        )
        self.assertEqual(signup.status_code, 201)
        self.assertEqual(signup.data["user"]["email"], "ada@example.com")
        self.assertFalse(signup.data["user"]["facebook_connected"])
        token = signup.data["token"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        me = self.client.get("/api/auth/me")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.data["name"], "Ada Lovelace")
        self.client.credentials()
        login = self.client.post(
            "/api/auth/login",
            {"email": "ada@example.com", "password": "strong-pass-123"},
            format="json",
        )
        self.assertEqual(login.status_code, 200)
        self.assertEqual(login.data["token"], token)

    def test_login_rejects_bad_password(self):
        User.objects.create_user(
            username="ada@example.com",
            email="ada@example.com",
            password="strong-pass-123",
        )
        response = self.client.post(
            "/api/auth/login",
            {"email": "ada@example.com", "password": "wrong-pass-123"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_me_requires_token(self):
        response = self.client.get("/api/auth/me")
        self.assertEqual(response.status_code, 401)
