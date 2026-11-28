from functools import lru_cache

from django.conf import settings
from pinecone import Pinecone, ServerlessSpec

from ai.exceptions import AIConfigurationError


@lru_cache(maxsize=1)
def get_pinecone_client():
    api_key = (settings.PINECONE_API_KEY or "").strip()
    if not api_key:
        raise AIConfigurationError("PINECONE_API_KEY is not set in backend/.env.")
    return Pinecone(api_key=api_key)


@lru_cache(maxsize=1)
def get_pinecone_index():
    index_name = (settings.PINECONE_INDEX or "").strip()
    if not index_name:
        raise AIConfigurationError("PINECONE_INDEX is not set in backend/.env.")
    return get_pinecone_client().Index(name=index_name)


def ensure_pinecone_index():
    """Create the serverless index if it does not exist. Returns True if created."""
    client = get_pinecone_client()
    name = settings.PINECONE_INDEX
    if client.has_index(name):
        return False
    client.create_index(
        name=name,
        dimension=settings.EMBEDDING_DIMENSION,
        metric="cosine",
        spec=ServerlessSpec(cloud=settings.PINECONE_CLOUD, region=settings.PINECONE_REGION),
    )
    return True
