"""Pinecone access. Every call is scoped to one user's namespace."""

import logging
from dataclasses import dataclass

from pinecone.exceptions import NotFoundException, PineconeException

from ai.clients.pinecone_client import get_pinecone_index
from ai.exceptions import AIServiceError

logger = logging.getLogger(__name__)

UPSERT_BATCH_SIZE = 100
DELETE_BATCH_SIZE = 1000
# Pinecone metadata is limited to 40 KB per vector; chunks are ~1 KB so this is a safety cap.
MAX_METADATA_TEXT_CHARS = 8000


@dataclass(frozen=True)
class VectorMatch:
    id: str
    score: float
    metadata: dict


def namespace_for_user(user_id):
    return f"user_{int(user_id)}"


def vector_id(document_id, chunk_index):
    return f"doc{int(document_id)}-{int(chunk_index)}"


def upsert_document_chunks(*, user_id, document_id, filename, chunks, embeddings):
    if len(chunks) != len(embeddings):
        raise AIServiceError("Chunk and embedding counts differ.", "vector_store_error")
    vectors = [
        {
            "id": vector_id(document_id, index),
            "values": embedding,
            "metadata": {
                "document_id": int(document_id),
                "filename": filename,
                "chunk_index": index,
                "text": chunk[:MAX_METADATA_TEXT_CHARS],
            },
        }
        for index, (chunk, embedding) in enumerate(zip(chunks, embeddings))
    ]
    namespace = namespace_for_user(user_id)
    index = get_pinecone_index()
    try:
        for start in range(0, len(vectors), UPSERT_BATCH_SIZE):
            index.upsert(
                vectors=vectors[start:start + UPSERT_BATCH_SIZE],
                namespace=namespace,
                show_progress=False,
            )
    except PineconeException as exc:
        logger.warning("Pinecone upsert failed: %s", exc)
        raise AIServiceError("Could not store embeddings in Pinecone.", "vector_store_error") from exc


def query_user_vectors(*, user_id, vector, top_k):
    index = get_pinecone_index()
    try:
        response = index.query(
            vector=vector,
            top_k=top_k,
            namespace=namespace_for_user(user_id),
            include_metadata=True,
        )
    except NotFoundException:
        return []
    except PineconeException as exc:
        logger.warning("Pinecone query failed: %s", exc)
        raise AIServiceError("Knowledge base search failed.", "vector_store_error") from exc
    matches = getattr(response, "matches", None) or []
    return [
        VectorMatch(
            id=str(getattr(match, "id", "")),
            score=float(getattr(match, "score", 0.0) or 0.0),
            metadata=dict(getattr(match, "metadata", None) or {}),
        )
        for match in matches
    ]


def delete_document_vectors(*, user_id, document_id, chunk_count):
    if chunk_count <= 0:
        return
    ids = [vector_id(document_id, i) for i in range(chunk_count)]
    index = get_pinecone_index()
    namespace = namespace_for_user(user_id)
    try:
        for start in range(0, len(ids), DELETE_BATCH_SIZE):
            index.delete(ids=ids[start:start + DELETE_BATCH_SIZE], namespace=namespace)
    except NotFoundException:
        # Namespace or ids already gone — nothing to delete.
        return
    except PineconeException as exc:
        logger.warning("Pinecone delete failed: %s", exc)
        raise AIServiceError("Could not delete embeddings from Pinecone.", "vector_store_error") from exc
