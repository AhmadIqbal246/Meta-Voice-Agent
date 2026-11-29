"""Embeddings with a local sentence-transformers model.

Vectors are L2-normalised, so cosine similarity in Pinecone works as intended.
BGE models expect an instruction prefix on search queries (not on documents).
"""

import logging

from django.conf import settings

from ai.clients.embedding_model import get_embedding_model
from ai.exceptions import AIServiceError

logger = logging.getLogger(__name__)


def embed_documents(texts):
    """Embed document chunks. Returns one vector (list of floats) per input text."""
    texts = list(texts)
    if not texts:
        return []
    return _encode(texts, prompt=None)


def embed_query(text):
    """Embed a single search query."""
    text = (text or "").strip()
    if not text:
        raise AIServiceError("Cannot embed an empty query.", "invalid_input")
    instruction = (settings.EMBEDDING_QUERY_INSTRUCTION or "").strip()
    # .env loaders strip trailing spaces, so add the separator here.
    return _encode([text], prompt=f"{instruction} " if instruction else None)[0]


def _encode(texts, *, prompt):
    model = get_embedding_model()
    try:
        vectors = model.encode(
            texts,
            prompt=prompt,
            batch_size=max(1, settings.EMBEDDING_BATCH_SIZE),
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
    except Exception as exc:
        logger.exception("Embedding %s text(s) failed", len(texts))
        raise AIServiceError("Could not generate embeddings.", "embedding_failed") from exc

    result = [vector.tolist() for vector in vectors]
    if len(result) != len(texts) or any(len(v) != settings.EMBEDDING_DIMENSION for v in result):
        raise AIServiceError(
            "Embedding output does not match EMBEDDING_DIMENSION / the Pinecone index.",
            "embedding_failed",
        )
    return result
