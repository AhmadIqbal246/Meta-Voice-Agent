from dataclasses import dataclass

from django.conf import settings

from ai.services.embedding_service import embed_query
from ai.services.vector_store_service import query_user_vectors


@dataclass(frozen=True)
class RetrievedChunk:
    text: str
    filename: str
    document_id: int | None
    score: float


def retrieve(user_id, query, *, top_k=None, min_score=None):
    """Return the user's most relevant knowledge chunks for ``query``.

    Only the user's own Pinecone namespace is searched. Matches below the
    minimum similarity score are dropped. Raises ``AIServiceError`` on failure.
    """
    query = (query or "").strip()
    if not query:
        return []
    top_k = top_k or settings.RAG_TOP_K
    threshold = settings.RAG_MIN_SCORE if min_score is None else min_score

    vector = embed_query(query)
    matches = query_user_vectors(user_id=user_id, vector=vector, top_k=top_k)

    chunks = []
    for match in matches:
        text = str(match.metadata.get("text") or "").strip()
        if not text or match.score < threshold:
            continue
        document_id = match.metadata.get("document_id")
        chunks.append(
            RetrievedChunk(
                text=text,
                filename=str(match.metadata.get("filename") or "document"),
                document_id=int(document_id) if document_id is not None else None,
                score=match.score,
            )
        )
    return chunks
