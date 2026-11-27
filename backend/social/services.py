import logging
from datetime import timedelta
from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth.models import User
from django.core import signing
from django.utils import timezone
from rest_framework.authtoken.models import Token

from social.constants import (
    CONNECT_OAUTH_SALT,
    FACEBOOK_CONNECT_SCOPES,
    FACEBOOK_LOGIN_SCOPES,
    LOGIN_OAUTH_SALT,
)
from social.graph import GraphAPIError, graph_get
from social.models import BusinessPortfolio, FacebookAccount, FacebookPage, WhatsAppPhoneNumber

logger = logging.getLogger(__name__)


class SocialServiceError(Exception):
    def __init__(self, message, code="social_error"):
        super().__init__(message)
        self.code = code


def get_facebook_account(user):
    account = FacebookAccount.objects.filter(user=user).first()
    if account is None:
        raise SocialServiceError("Facebook account is not connected.", "not_connected")
    return account


def build_login_url():
    if not settings.FACEBOOK_LOGIN_APP_ID or not settings.FACEBOOK_LOGIN_APP_SECRET:
        raise SocialServiceError(
            "Facebook login app id and secret are not configured.",
            "not_configured",
        )
    state = signing.dumps({"purpose": "facebook_login"}, salt=LOGIN_OAUTH_SALT)
    params = {
        "client_id": settings.FACEBOOK_LOGIN_APP_ID,
        "redirect_uri": settings.FACEBOOK_LOGIN_REDIRECT_URI,
        "state": state,
        "scope": FACEBOOK_LOGIN_SCOPES,
        "response_type": "code",
    }
    version = settings.FACEBOOK_GRAPH_VERSION.strip("/")
    return f"https://www.facebook.com/{version}/dialog/oauth?{urlencode(params)}"


def build_connect_url(user):
    if not settings.FACEBOOK_CONNECT_APP_ID or not settings.FACEBOOK_CONNECT_APP_SECRET:
        raise SocialServiceError(
            "Facebook connect app id and secret are not configured.",
            "not_configured",
        )
    state = signing.dumps(
        {"purpose": "facebook_connect", "user_id": user.id},
        salt=CONNECT_OAUTH_SALT,
    )
    params = {
        "client_id": settings.FACEBOOK_CONNECT_APP_ID,
        "redirect_uri": settings.FACEBOOK_CONNECT_REDIRECT_URI,
        "state": state,
        "scope": FACEBOOK_CONNECT_SCOPES,
        "response_type": "code",
    }
    version = settings.FACEBOOK_GRAPH_VERSION.strip("/")
    return f"https://www.facebook.com/{version}/dialog/oauth?{urlencode(params)}"


def _resolve_login_user(facebook_user_id, name, email):
    username = f"fb_login_{facebook_user_id}"
    user = User.objects.filter(username=username).first()
    if user is None and email:
        user = User.objects.filter(email__iexact=email).first()
    if user is None:
        user = User(username=username, email=email or "", first_name=name or "")
        user.set_unusable_password()
        user.save()
        return user
    updates = []
    if name and user.first_name != name:
        user.first_name = name
        updates.append("first_name")
    if email and user.email != email:
        user.email = email
        updates.append("email")
    if user.username != username and not User.objects.filter(username=username).exclude(id=user.id).exists():
        user.username = username
        updates.append("username")
    if updates:
        user.save(update_fields=updates)
    return user


def login_with_facebook_code(code, state):
    try:
        payload = signing.loads(state, salt=LOGIN_OAUTH_SALT, max_age=600)
        if payload.get("purpose") != "facebook_login":
            raise SocialServiceError("Invalid OAuth state.", "invalid_state")
    except (signing.BadSignature, signing.SignatureExpired, KeyError, TypeError) as exc:
        raise SocialServiceError("Invalid OAuth state.", "invalid_state") from exc
    try:
        token_data = graph_get(
            "oauth/access_token",
            {
                "client_id": settings.FACEBOOK_LOGIN_APP_ID,
                "client_secret": settings.FACEBOOK_LOGIN_APP_SECRET,
                "redirect_uri": settings.FACEBOOK_LOGIN_REDIRECT_URI,
                "code": code,
            },
        )
        access_token = token_data["access_token"]
        profile = graph_get("me", {"fields": "id,name,email", "access_token": access_token})
        facebook_user_id = profile["id"]
    except (GraphAPIError, KeyError) as exc:
        logger.warning("Facebook login exchange failed: %s", exc)
        raise SocialServiceError("Facebook login exchange failed.", "facebook_exchange_failed") from exc
    name = profile.get("name") or ""
    email = (profile.get("email") or "").strip().lower()
    user = _resolve_login_user(facebook_user_id, name, email)
    auth_token, _created = Token.objects.get_or_create(user=user)
    return auth_token.key, user


def connect_with_facebook_code(code, state):
    try:
        payload = signing.loads(state, salt=CONNECT_OAUTH_SALT, max_age=600)
        if payload.get("purpose") != "facebook_connect":
            raise SocialServiceError("Invalid OAuth state.", "invalid_state")
        user_id = payload["user_id"]
    except (signing.BadSignature, signing.SignatureExpired, KeyError, TypeError) as exc:
        raise SocialServiceError("Invalid OAuth state.", "invalid_state") from exc
    user = User.objects.filter(id=user_id).first()
    if user is None:
        raise SocialServiceError("Invalid OAuth state.", "invalid_state")
    try:
        token_data = graph_get(
            "oauth/access_token",
            {
                "client_id": settings.FACEBOOK_CONNECT_APP_ID,
                "client_secret": settings.FACEBOOK_CONNECT_APP_SECRET,
                "redirect_uri": settings.FACEBOOK_CONNECT_REDIRECT_URI,
                "code": code,
            },
        )
        access_token = token_data["access_token"]
        profile = graph_get("me", {"fields": "id,name,email", "access_token": access_token})
        facebook_user_id = profile["id"]
    except (GraphAPIError, KeyError) as exc:
        logger.warning("Facebook connect exchange failed: %s", exc)
        raise SocialServiceError("Facebook connect exchange failed.", "facebook_exchange_failed") from exc
    existing = FacebookAccount.objects.filter(facebook_user_id=facebook_user_id).exclude(user=user).first()
    if existing is not None:
        clear_facebook_integration(existing.user)
    expires_in = token_data.get("expires_in")
    expires_at = timezone.now() + timedelta(seconds=int(expires_in)) if expires_in else None
    account, _created = FacebookAccount.objects.update_or_create(
        user=user,
        defaults={
            "facebook_user_id": facebook_user_id,
            "name": profile.get("name") or "",
            "email": (profile.get("email") or "").strip().lower(),
            "access_token": access_token,
            "token_expires_at": expires_at,
        },
    )
    return account


def clear_facebook_integration(user):
    WhatsAppPhoneNumber.objects.filter(user=user).delete()
    BusinessPortfolio.objects.filter(user=user).delete()
    FacebookPage.objects.filter(user=user).delete()
    deleted, _counts = FacebookAccount.objects.filter(user=user).delete()
    return deleted > 0


def disconnect_facebook_account(user):
    if not FacebookAccount.objects.filter(user=user).exists():
        raise SocialServiceError("Facebook account is not connected.", "not_connected")
    clear_facebook_integration(user)

