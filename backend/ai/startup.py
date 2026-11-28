"""Warm up AI resources when the web server starts.

Loading the sentence-transformers model takes several seconds; doing it lazily
made the first knowledge search (e.g. the first question in a voice call) feel
stuck. ``warm_up_ai()`` is called from ``backend/asgi.py`` so it only runs for
the web server, not for ``migrate``, ``shell`` or tests.
"""

import logging
import time

from django.conf import settings

logger = logging.getLogger(__name__)


def warm_up_ai():
    """Load the embedding model and create API clients. Never raises."""
    if not settings.AI_WARMUP_ON_STARTUP:
        logger.info("AI warm-up disabled (AI_WARMUP_ON_STARTUP=0)")
        return
    _warm("embedding model", _warm_embedding_model)
    _warm("Pinecone index", _warm_pinecone)
    _warm("Gemini client", _warm_gemini)


def _warm(name, func):
    started = time.monotonic()
    try:
        func()
    except Exception as exc:
        # The app still works: the resource is loaded lazily on first use.
        logger.warning("Warm-up of %s failed (will retry on first use): %s", name, exc)
        return
    logger.info("Warm-up: %s ready in %.1fs", name, time.monotonic() - started)


def _warm_embedding_model():
    from ai.clients.embedding_model import get_embedding_model
    from ai.services.embedding_service import embed_query

    get_embedding_model()
    # The first encode() also initialises PyTorch kernels; do it now, not on a user request.
    embed_query("warm up")


def _warm_pinecone():
    from ai.clients.pinecone_client import get_pinecone_index

    if settings.PINECONE_API_KEY:
        get_pinecone_index()


def _warm_gemini():
    from ai.clients.gemini_client import get_gemini_client

    if settings.GEMINI_API_KEY:
        get_gemini_client()
