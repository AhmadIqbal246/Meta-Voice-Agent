"""Background pipeline: extract → chunk → embed → upsert → status."""

import logging

from django.conf import settings
from django.utils import timezone

from ai.exceptions import AIServiceError
from ai.services.embedding_service import embed_documents
from ai.services.vector_store_service import delete_document_vectors, upsert_document_chunks
from knowledge.models import Document
from knowledge.services.chunking_service import split_text
from knowledge.services.extraction_service import ExtractionError, extract_text

logger = logging.getLogger(__name__)

NO_TEXT_MESSAGE = (
    "No extractable text found. Scanned or image-only PDFs are not supported."
)
UNEXPECTED_ERROR_MESSAGE = "Unexpected error while processing the document."


class ProcessingError(Exception):
    pass


def process_document(document_id):
    try:
        document = Document.objects.get(id=document_id)
    except Document.DoesNotExist:
        logger.info("Document %s was deleted before processing started", document_id)
        return

    chunks = []
    try:
        text = extract_text(document.file.path, document.extension)
        chunks = split_text(
            text,
            chunk_size=settings.KB_CHUNK_SIZE,
            overlap=settings.KB_CHUNK_OVERLAP,
        )
        if not chunks:
            raise ProcessingError(NO_TEXT_MESSAGE)
        if len(chunks) > settings.KB_MAX_CHUNKS_PER_DOCUMENT:
            raise ProcessingError(
                f"Document is too large ({len(chunks)} sections; the limit is "
                f"{settings.KB_MAX_CHUNKS_PER_DOCUMENT}). Split it into smaller files."
            )
        embeddings = embed_documents(chunks)
        upsert_document_chunks(
            user_id=document.user_id,
            document_id=document.id,
            filename=document.filename,
            chunks=chunks,
            embeddings=embeddings,
        )
    except (ExtractionError, ProcessingError, AIServiceError) as exc:
        _mark_failed(document, str(exc), len(chunks))
        return
    except Exception:
        logger.exception("Processing document %s failed", document.id)
        _mark_failed(document, UNEXPECTED_ERROR_MESSAGE, len(chunks))
        return

    # Use update() so a row deleted mid-processing is not recreated by save().
    updated = Document.objects.filter(id=document.id).update(
        status=Document.STATUS_READY,
        chunk_count=len(chunks),
        error_message="",
        updated_at=timezone.now(),
    )
    if not updated:
        logger.info("Document %s was deleted during processing; removing vectors", document.id)
        _cleanup_vectors(document, len(chunks))
        return
    logger.info("Document %s processed into %s chunks", document.id, len(chunks))


def _mark_failed(document, message, attempted_chunks):
    logger.warning("Document %s failed: %s", document.id, message)
    _cleanup_vectors(document, attempted_chunks)
    Document.objects.filter(id=document.id).update(
        status=Document.STATUS_FAILED,
        chunk_count=0,
        error_message=message[:1000],
        updated_at=timezone.now(),
    )


def _cleanup_vectors(document, chunk_count):
    if not chunk_count:
        return
    try:
        delete_document_vectors(
            user_id=document.user_id,
            document_id=document.id,
            chunk_count=chunk_count,
        )
    except Exception:
        logger.exception("Could not clean up vectors for document %s", document.id)
