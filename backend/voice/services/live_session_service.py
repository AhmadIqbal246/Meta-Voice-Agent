"""Gemini Live (native audio, full-duplex) session setup."""

from django.conf import settings
from google.genai import types

from ai.clients.gemini_client import get_gemini_client
from ai.prompts.voice_prompt import build_voice_system_prompt
from voice.tools import get_tool_declarations

# Audio formats required by Gemini Live.
INPUT_AUDIO_MIME_TYPE = "audio/pcm;rate=16000"  # 16 kHz, 16-bit, mono, little-endian
OUTPUT_SAMPLE_RATE = 24000  # Gemini replies with 24 kHz, 16-bit, mono PCM


def build_live_config(business_name):
    # Without explicit language codes Gemini auto-detects the language of each
    # utterance, so accented English is sometimes transcribed in another script
    # (e.g. English words written in Devanagari). Pinning the language fixes it.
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
