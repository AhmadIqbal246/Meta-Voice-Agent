import hashlib
import hmac

from django.conf import settings


def verify_subscription_challenge(mode, token, challenge):
    expected = (settings.META_WEBHOOK_VERIFY_TOKEN or "").strip()
    if mode != "subscribe" or not expected or not challenge:
        return None
    if token != expected:
        return None
    return challenge


def _signature_secrets():
    secrets = []
    messenger_secret = (settings.FACEBOOK_MESSENGER_APP_SECRET or "").strip()
    meta_secret = (settings.META_APP_SECRET or "").strip()
    if messenger_secret:
        secrets.append(messenger_secret)
    if meta_secret and meta_secret not in secrets:
        secrets.append(meta_secret)
    return secrets


def verify_request_signature(raw_body, signature_header):
    secrets = _signature_secrets()
    if not secrets:
        return True
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    provided = signature_header.split("=", 1)[1]
    for secret in secrets:
        digest = hmac.new(
            secret.encode("utf-8"),
            msg=raw_body,
            digestmod=hashlib.sha256,
        ).hexdigest()
        if hmac.compare_digest(provided, digest):
            return True
    return False
