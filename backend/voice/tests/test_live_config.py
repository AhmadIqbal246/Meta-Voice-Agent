from django.test import SimpleTestCase, override_settings

from ai.prompts.voice_prompt import build_voice_system_prompt
from voice.services.live_session_service import build_live_config


class LiveConfigLanguageTests(SimpleTestCase):
    @override_settings(VOICE_LANGUAGE_CODES=["en-US"], VOICE_RESPONSE_LANGUAGE="English")
    def test_language_is_pinned_for_transcription_and_speech(self):
        config = build_live_config("Cafe")
        self.assertEqual(config.input_audio_transcription.language_codes, ["en-US"])
        self.assertEqual(config.output_audio_transcription.language_codes, ["en-US"])
        self.assertEqual(config.speech_config.language_code, "en-US")
        self.assertIn("Always speak in English", config.system_instruction)

    @override_settings(VOICE_LANGUAGE_CODES=[], VOICE_RESPONSE_LANGUAGE="")
    def test_empty_settings_fall_back_to_auto_detection(self):
        config = build_live_config("Cafe")
        self.assertIsNone(config.input_audio_transcription.language_codes)
        self.assertIsNone(config.speech_config.language_code)
        self.assertIn("caller's language", config.system_instruction)

    @override_settings(VOICE_LANGUAGE_CODES=["en-US", "ur-PK"])
    def test_primary_language_is_first_code(self):
        from voice.services.live_session_service import primary_language_code

        self.assertEqual(primary_language_code(), "en-US")

    @override_settings(VOICE_LANGUAGE_CODES=[])
    def test_primary_language_empty_when_auto(self):
        from voice.services.live_session_service import primary_language_code

        self.assertEqual(primary_language_code(), "")

    def test_prompt_includes_business_and_tools(self):
        prompt = build_voice_system_prompt("Cafe", "English")
        for expected in ("Cafe", "search_knowledge_base", "end_call", "transfer_call"):
            self.assertIn(expected, prompt)
