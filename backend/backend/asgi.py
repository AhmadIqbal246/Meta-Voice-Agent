"""
ASGI config for backend project.

HTTP requests go to Django; WebSocket connections (the web voice agent) go to
Django Channels. Run locally with ``python manage.py runserver`` (daphne).
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')

# Initialise Django before importing anything that touches models.
django_asgi_app = get_asgi_application()

from channels.routing import ProtocolTypeRouter, URLRouter  # noqa: E402
from channels.security.websocket import OriginValidator  # noqa: E402
from django.conf import settings  # noqa: E402

from ai.startup import warm_up_ai  # noqa: E402
from voice.routing import websocket_urlpatterns  # noqa: E402

# Load the embedding model and API clients before serving the first request,
# so the first voice/chat question isn't delayed by model loading.
warm_up_ai()

application = ProtocolTypeRouter(
    {
        'http': django_asgi_app,
        'websocket': OriginValidator(
            URLRouter(websocket_urlpatterns),
            settings.VOICE_ALLOWED_ORIGINS,
        ),
    }
)
