"""Browser ⇄ Gemini Live relay for the web voice agent.

Protocol (see docs/prd-ai-rag-chatbot.md §9):
  client → server  JSON {"type": "start", "token": "<api token>"}   (first message)
                   binary 16 kHz PCM16 mono microphone frames
                   JSON {"type": "end"}                              (hang up)
  server → client  binary 24 kHz PCM16 mono agent audio
                   JSON events from voice.services.event_service
"""

import asyncio
import json
import logging

from asgiref.sync import sync_to_async
from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.conf import settings
from google.genai import errors as genai_errors

from ai.clients.embedding_model import get_embedding_model
from ai.exceptions import AIConfigurationError
from ai.prompts.voice_prompt import SESSION_START_MESSAGE, TIME_LIMIT_WARNING_MESSAGE
from ai.services.business_service import get_business_name
from knowledge.services.document_service import user_has_ready_documents
from voice.services import event_service as ev
from voice.services.auth_service import authenticate_token
from voice.services.live_session_service import (
    OUTPUT_SAMPLE_RATE,
    audio_blob,
    open_live_session,
    primary_language_code,
)
from voice.tools import ACTION_END_CALL, ACTION_TRANSFER_CALL, ToolContext, dispatch

logger = logging.getLogger(__name__)

AUTH_TIMEOUT_SECONDS = 10
AUDIO_QUEUE_MAX_FRAMES = 100  # a few seconds of audio; older frames are dropped if Gemini lags
MAX_AUDIO_FRAME_BYTES = 64 * 1024
GOODBYE_GRACE_SECONDS = 8  # max wait for the farewell to finish after end/transfer
TIME_LIMIT_WARNING_SECONDS = 20

CLOSE_UNAUTHORIZED = 4401
CLOSE_CONFLICT = 4409


class VoiceConsumer(AsyncWebsocketConsumer):
    # One live session per user per server process (Gemini free tier allows very few).
    _active_user_ids: set[int] = set()

    async def connect(self):
        self.user_id = None
        self.session_task = None
        self.starting = False
        self.audio_queue = asyncio.Queue(maxsize=AUDIO_QUEUE_MAX_FRAMES)
        self.end_event = asyncio.Event()
        self.end_reason = None
        self.pending_end_reason = None
        self.client_connected = True
        self.ended_sent = False
        self.background_tasks = set()
        await self.accept()
        self.auth_timer = asyncio.create_task(self._auth_timeout())

    async def disconnect(self, code):
        self.client_connected = False
        self._request_end(ev.REASON_USER_HANGUP)
        if self.auth_timer:
            self.auth_timer.cancel()
        if self.session_task and not self.session_task.done():
            self.session_task.cancel()
            try:
                await self.session_task
            except asyncio.CancelledError:
                pass
            except Exception:
                logger.exception("Voice session ended with an error during disconnect")
        for task in list(self.background_tasks):
            task.cancel()
        self._release_user()

    # ------------------------------------------------------------------ inbound

    async def receive(self, text_data=None, bytes_data=None):
        if bytes_data is not None:
            self._enqueue_audio(bytes_data)
            return
        try:
            message = json.loads(text_data or "")
        except json.JSONDecodeError:
            await self._send_error("Invalid message.")
            return
        if not isinstance(message, dict):
            await self._send_error("Invalid message.")
            return

        message_type = message.get("type")
        if message_type == "start":
            await self._handle_start(message)
        elif message_type == "end":
            self._request_end(ev.REASON_USER_HANGUP)
        else:
            await self._send_error("Unknown message type.")

    def _enqueue_audio(self, frame):
        if self.session_task is None or self.end_event.is_set() or self.pending_end_reason:
            return
        if not frame or len(frame) > MAX_AUDIO_FRAME_BYTES or len(frame) % 2:
            return  # PCM16 frames are non-empty and an even number of bytes
        if self.audio_queue.full():
            try:
                self.audio_queue.get_nowait()  # drop the oldest frame to stay real-time
            except asyncio.QueueEmpty:
                pass
        self.audio_queue.put_nowait(frame)

    async def _handle_start(self, message):
        if self.starting or self.session_task is not None:
            return
        self.starting = True
        user = await authenticate_token(message.get("token"))
        if user is None:
            await self._send_error("Authentication failed. Please log in again.", code="unauthorized")
            await self.close(code=CLOSE_UNAUTHORIZED)
            return
        if user.id in self._active_user_ids:
            await self._send_error(
                "You already have an active voice call in another tab.", code="already_active"
            )
            await self.close(code=CLOSE_CONFLICT)
            return

        self.auth_timer.cancel()
        self.user_id = user.id
        self._active_user_ids.add(user.id)
        business_name, has_documents = await self._load_profile(user.id)
        if has_documents:
            self._track(asyncio.create_task(self._warm_embedding_model()))
        self.session_task = asyncio.create_task(self._run_session(business_name, has_documents))

    async def _warm_embedding_model(self):
        """Load the local embedding model while the call connects, so the first
        knowledge search isn't delayed by model loading."""
        try:
            await sync_to_async(get_embedding_model, thread_sensitive=False)()
        except Exception:
            logger.warning("Embedding model warm-up failed; searches will report an error")

    def _track(self, task):
        self.background_tasks.add(task)
        task.add_done_callback(self.background_tasks.discard)

    async def _auth_timeout(self):
        await asyncio.sleep(AUTH_TIMEOUT_SECONDS)
        if self.user_id is None and self.client_connected:
            await self._send_error("Authentication timed out.", code="unauthorized")
            await self.close(code=CLOSE_UNAUTHORIZED)

    @database_sync_to_async
    def _load_profile(self, user_id):
        return get_business_name(user_id), user_has_ready_documents(user_id)

    # ------------------------------------------------------------------ session

    async def _run_session(self, business_name, has_documents):
        context = ToolContext(
            user_id=self.user_id,
            transfer_number=(settings.HUMAN_TRANSFER_NUMBER or "").strip(),
        )
        try:
            async with open_live_session(business_name) as session:
                await self._send_event(
                    ev.EVENT_READY,
                    has_documents=has_documents,
                    max_seconds=settings.VOICE_MAX_SESSION_SECONDS,
                    output_sample_rate=OUTPUT_SAMPLE_RATE,
                    # The browser transcribes the caller in this language.
                    language_code=primary_language_code(),
                )
                await session.send_realtime_input(text=SESSION_START_MESSAGE)
                await self._run_until_end(session, context)
        except asyncio.CancelledError:
            raise
        except AIConfigurationError as exc:
            logger.error("Voice agent not configured: %s", exc)
            await self._fail("The voice agent is not configured on the server.")
        except genai_errors.APIError as exc:
            if self.end_event.is_set():
                pass  # Gemini closed the socket while we were ending: not an error.
            else:
                logger.warning("Gemini Live error (code=%s): %s", exc.code, exc)
                await self._fail(_friendly_live_error(exc))
        except Exception:
            logger.exception("Voice session crashed")
            await self._fail("The voice session stopped unexpectedly.")
        finally:
            await self._finish()

    async def _run_until_end(self, session, context):
        workers = [
            asyncio.create_task(self._pump_audio(session)),
            asyncio.create_task(self._pump_responses(session, context)),
            asyncio.create_task(self._session_timer(session)),
        ]
        end_waiter = asyncio.create_task(self.end_event.wait())
        try:
            done, _pending = await asyncio.wait(
                [*workers, end_waiter], return_when=asyncio.FIRST_COMPLETED
            )
            for task in done:
                if task is not end_waiter and not task.cancelled() and task.exception():
                    raise task.exception()
            if not self.end_event.is_set():
                # A worker finished without an explicit end (e.g. Gemini closed the stream).
                self._request_end(ev.REASON_SESSION_CLOSED)
        finally:
            for task in [*workers, end_waiter]:
                task.cancel()
            await asyncio.gather(*workers, end_waiter, return_exceptions=True)

    async def _pump_audio(self, session):
        while True:
            frame = await self.audio_queue.get()
            await session.send_realtime_input(audio=audio_blob(frame))

    async def _pump_responses(self, session, context):
        while not self.end_event.is_set():
            # receive() yields one model turn and then returns; loop for the next turn.
            async for message in session.receive():
                await self._handle_server_message(session, message, context)
                if self.end_event.is_set():
                    return

    async def _session_timer(self, session):
        max_seconds = max(30, settings.VOICE_MAX_SESSION_SECONDS)
        await asyncio.sleep(max_seconds - TIME_LIMIT_WARNING_SECONDS)
        if not self.pending_end_reason:
            try:
                await session.send_realtime_input(text=TIME_LIMIT_WARNING_MESSAGE)
            except Exception:
                logger.warning("Could not send the time-limit warning to Gemini")
        await asyncio.sleep(TIME_LIMIT_WARNING_SECONDS)
        self._request_end(self.pending_end_reason or ev.REASON_TIME_LIMIT)

    async def _handle_server_message(self, session, message, context):
        content = message.server_content
        if content is not None:
            if content.interrupted:
                await self._send_event(ev.EVENT_INTERRUPTED)
            if content.model_turn and content.model_turn.parts:
                for part in content.model_turn.parts:
                    inline = part.inline_data
                    if inline and inline.data and self.client_connected:
                        await self.send(bytes_data=inline.data)
            if content.input_transcription and content.input_transcription.text:
                await self._send_event(
                    ev.EVENT_TRANSCRIPT, role=ev.ROLE_USER, text=content.input_transcription.text
                )
            if content.output_transcription and content.output_transcription.text:
                await self._send_event(
                    ev.EVENT_TRANSCRIPT, role=ev.ROLE_AGENT, text=content.output_transcription.text
                )
            if content.turn_complete:
                await self._send_event(ev.EVENT_TURN_COMPLETE)
                if self.pending_end_reason:
                    # The farewell has been fully generated; finish the call.
                    self._request_end(self.pending_end_reason)

        if message.tool_call and message.tool_call.function_calls:
            await self._handle_tool_calls(session, message.tool_call.function_calls, context)

        if message.go_away is not None:
            logger.info("Gemini Live sent go_away; ending session")
            self._begin_ending(ev.REASON_TIME_LIMIT)

    async def _handle_tool_calls(self, session, function_calls, context):
        from google.genai import types

        responses = []
        for call in function_calls:
            await self._send_event(ev.EVENT_TOOL, name=call.name, status=ev.TOOL_STARTED)
            result = await dispatch(call.name, call.args, context)
            responses.append(
                types.FunctionResponse(id=call.id, name=call.name, response=result.response)
            )
            await self._send_event(ev.EVENT_TOOL, name=call.name, status=ev.TOOL_DONE)
            if result.action == ACTION_TRANSFER_CALL:
                await self._send_event(ev.EVENT_TRANSFER, number=context.transfer_number)
                self._begin_ending(ev.REASON_TRANSFERRED)
            elif result.action == ACTION_END_CALL:
                self._begin_ending(ev.REASON_AGENT_ENDED)
        await session.send_tool_response(function_responses=responses)

    # ------------------------------------------------------------------ ending

    def _begin_ending(self, reason):
        """Stop listening, let the agent finish its last sentence, then end."""
        if self.pending_end_reason or self.end_event.is_set():
            return
        self.pending_end_reason = reason
        self._track(asyncio.create_task(self._end_after_grace(reason)))

    async def _end_after_grace(self, reason):
        await asyncio.sleep(GOODBYE_GRACE_SECONDS)
        self._request_end(reason)

    def _request_end(self, reason):
        if not self.end_event.is_set():
            self.end_reason = reason
            self.end_event.set()

    async def _fail(self, message):
        self._request_end(ev.REASON_ERROR)
        await self._send_error(message)

    async def _finish(self):
        self._release_user()
        if self.client_connected and not self.ended_sent:
            self.ended_sent = True
            await self._send_event(ev.EVENT_ENDED, reason=self.end_reason or ev.REASON_SESSION_CLOSED)
            # The browser closes the socket after playing any buffered audio.

    def _release_user(self):
        if self.user_id is not None:
            self._active_user_ids.discard(self.user_id)

    # ------------------------------------------------------------------ output

    async def _send_event(self, event_type, **data):
        if not self.client_connected:
            return
        try:
            await self.send(text_data=ev.build_event(event_type, **data))
        except Exception:
            self.client_connected = False

    async def _send_error(self, message, code="voice_error"):
        await self._send_event(ev.EVENT_ERROR, message=message, code=code)


def _friendly_live_error(exc):
    code = getattr(exc, "code", None)
    if code == 429:
        return "The voice service quota was reached (Gemini free tier). Try again later."
    if code in (401, 403):
        return "The Gemini API key is invalid or has no access to the Live model."
    if code in (404, 1008):
        return "The voice model is not available. Check GEMINI_LIVE_MODEL on the server."
    return "The voice service disconnected. Please try again."
