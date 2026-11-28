"""Authenticate a voice WebSocket with the user's existing API token.

The token is sent in the first WebSocket message (not the URL), so it does not
end up in server access logs.
"""

from channels.db import database_sync_to_async
from rest_framework.authtoken.models import Token

MAX_TOKEN_LENGTH = 64


@database_sync_to_async
def authenticate_token(token_key):
    if not isinstance(token_key, str) or not token_key or len(token_key) > MAX_TOKEN_LENGTH:
        return None
    token = Token.objects.select_related("user").filter(key=token_key).first()
    if token is None or not token.user.is_active:
        return None
    return token.user
