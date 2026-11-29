import json

from channels.testing import WebsocketCommunicator
from django.test import TransactionTestCase, override_settings

from backend.asgi import application

ALLOWED_ORIGIN = (b"origin", b"http://localhost:3000")


@override_settings(VOICE_ALLOWED_ORIGINS=["http://localhost:3000"])
class VoiceConsumerAuthTests(TransactionTestCase):
    async def test_rejects_invalid_token(self):
        communicator = WebsocketCommunicator(application, "/ws/voice/", headers=[ALLOWED_ORIGIN])
        connected, _ = await communicator.connect()
        self.assertTrue(connected)
        await communicator.send_to(text_data=json.dumps({"type": "start", "token": "nope"}))
        event = json.loads(await communicator.receive_from())
        self.assertEqual(event["type"], "error")
        self.assertEqual(event["code"], "unauthorized")
        output = await communicator.receive_output()
        self.assertEqual(output["type"], "websocket.close")
        self.assertEqual(output["code"], 4401)
        await communicator.disconnect()

    async def test_rejects_unknown_origin(self):
        communicator = WebsocketCommunicator(
            application, "/ws/voice/", headers=[(b"origin", b"http://evil.example")]
        )
        connected, _ = await communicator.connect()
        self.assertFalse(connected)

    async def test_rejects_invalid_json(self):
        communicator = WebsocketCommunicator(application, "/ws/voice/", headers=[ALLOWED_ORIGIN])
        await communicator.connect()
        await communicator.send_to(text_data="not json")
        event = json.loads(await communicator.receive_from())
        self.assertEqual(event["type"], "error")
        await communicator.disconnect()
