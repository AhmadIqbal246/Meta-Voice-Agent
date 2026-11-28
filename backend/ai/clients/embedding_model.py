"""Local sentence-transformers embedding model (default: BAAI/bge-base-en-v1.5).

The model is loaded lazily, once per process, and shared across threads.
The first load downloads the weights into the Hugging Face cache.
"""

import logging
import threading

from django.conf import settings

from ai.exceptions import AIServiceError

logger = logging.getLogger(__name__)

_model = None
_lock = threading.Lock()


def get_embedding_model():
    global _model
    if _model is not None:
        return _model
    with _lock:
        if _model is None:
            _model = _load_model()
    return _model


def _load_model():
    # Imported here so Django management commands and tests that don't embed
    # anything don't pay the PyTorch import cost.
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise AIServiceError(
            "sentence-transformers is not installed. Run pip install -r requirements.txt.",
            "embedding_failed",
        ) from exc

    model_name = settings.EMBEDDING_MODEL
    token = (settings.HUGGINGFACEHUB_API_TOKEN or "").strip() or None
    logger.info("Loading embedding model %s on %s", model_name, settings.EMBEDDING_DEVICE)
    try:
        model = SentenceTransformer(model_name, device=settings.EMBEDDING_DEVICE, token=token)
    except Exception as exc:
        logger.exception("Could not load embedding model %s", model_name)
        raise AIServiceError(
            f"Could not load the embedding model '{model_name}'. Check EMBEDDING_MODEL and "
            "your internet connection for the first download.",
            "embedding_failed",
        ) from exc

    dimension = model.get_embedding_dimension()
    if dimension != settings.EMBEDDING_DIMENSION:
        raise AIServiceError(
            f"Embedding model '{model_name}' produces {dimension}-dimension vectors but "
            f"EMBEDDING_DIMENSION is {settings.EMBEDDING_DIMENSION}. They must match the Pinecone index.",
            "embedding_failed",
        )
    return model
