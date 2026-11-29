from django.urls import path

from voice.consumers.voice_consumer import VoiceConsumer

websocket_urlpatterns = [
    path("ws/voice/", VoiceConsumer.as_asgi()),
]
