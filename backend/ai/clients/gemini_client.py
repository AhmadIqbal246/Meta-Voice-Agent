from functools import lru_cache

from django.conf import settings
from google import genai
from google.genai import types

from ai.exceptions import AIConfigurationError


@lru_cache(maxsize=1)
def get_gemini_client():
    """Return a shared Gemini client (sync + ``.aio`` async interfaces).

    The API version is pinned because newer SDKs default to ``v1``, where the
    Live (bidirectional audio) endpoint is not available and returns HTTP 404.
    """
    api_key = (settings.GEMINI_API_KEY or "").strip()
    if not api_key:
        raise AIConfigurationError("GEMINI_API_KEY is not set in backend/.env.")
    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(api_version=settings.GEMINI_API_VERSION),
    )
