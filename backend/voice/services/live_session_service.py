"""Gemini Live (native audio, full-duplex) session setup."""

from django.conf import settings
from google.genai import types

from ai.clients.gemini_client import get_gemini_client
from ai.prompts.voice_prompt import build_voice_system_prompt
from voice.tools import get_tool_declarations

# Audio formats required by Gemini Live.
INPUT_AUDIO_MIME_TYPE = "audio/pcm;rate=16000"  # 16 kHz, 16-bit, mono, little-endian
OUTPUT_SAMPLE_RATE = 24000  # Gemini replies with 24 kHz, 16-bit, mono PCM


def primary_language_code():
    """First configured BCP-47 code (e.g. 'en-US'), or '' for auto-detect."""
    codes = list(settings.VOICE_LANGUAGE_CODES)
    return codes[0] if codes else ""


def build_live_config(business_name):
    # speech_config.language_code IS enforced by the Gemini API: the agent
    # speaks this language. AudioTranscriptionConfig.language_codes is only
    # honoured on Vertex AI; the Gemini Developer API (AI Studio keys) silently
    # ignores it and auto-detects each utterance, so accented English can come
    # back in another script. The caller's on-screen transcript is therefore
    # produced in the browser with a fixed language (see the frontend
    # speech-transcriber); Gemini's input transcript is only a fallback.
    language_codes = list(settings.VOICE_LANGUAGE_CODES) or None
    return types.LiveConnectConfig(
        response_modalities=[types.Modality.AUDIO],
        system_instruction=build_voice_system_prompt(
            business_name, settings.VOICE_RESPONSE_LANGUAGE
        ),
        speech_config=types.SpeechConfig(
            language_code=language_codes[0] if language_codes else None,
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(
                    voice_name=settings.GEMINI_LIVE_VOICE,
                )
            ),
        ),
        tools=get_tool_declarations(),
        input_audio_transcription=types.AudioTranscriptionConfig(language_codes=language_codes),
        output_audio_transcription=types.AudioTranscriptionConfig(language_codes=language_codes),
    )


def open_live_session(business_name):
    """Async context manager yielding a connected ``AsyncSession``."""
    return get_gemini_client().aio.live.connect(
        model=settings.GEMINI_LIVE_MODEL,
        config=build_live_config(business_name),
    )


def audio_blob(pcm_bytes):
    return types.Blob(data=pcm_bytes, mime_type=INPUT_AUDIO_MIME_TYPE)
