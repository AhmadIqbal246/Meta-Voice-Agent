"""Knowledge base document lifecycle: upload, lookup, delete."""

import logging
from pathlib import Path

from django.conf import settings
from django.db import transaction

from ai.exceptions import AIServiceError
from ai.services.vector_store_service import delete_document_vectors
from common.background import run_in_background
from knowledge.constants import ALLOWED_EXTENSIONS
from knowledge.models import Document
from knowledge.services.processing_service import process_document

logger = logging.getLogger(__name__)


class KnowledgeServiceError(Exception):
    def __init__(self, message, code="knowledge_error"):
        super().__init__(message)
        self.code = code


def max_upload_bytes():
    return settings.KB_MAX_UPLOAD_MB * 1024 * 1024


def validate_upload(uploaded_file):
    """Raise ``KnowledgeServiceError`` if the file can't be accepted."""
    if uploaded_file is None:
        raise KnowledgeServiceError("Choose a file to upload.", "validation_error")
    extension = Path(uploaded_file.name or "").suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_EXTENSIONS))
        raise KnowledgeServiceError(
            f"Unsupported file type. Allowed types: {allowed}.", "validation_error"
        )
    if not uploaded_file.size:
        raise KnowledgeServiceError("The file is empty.", "validation_error")
    if uploaded_file.size > max_upload_bytes():
        raise KnowledgeServiceError(
            f"File is too large. Maximum size is {settings.KB_MAX_UPLOAD_MB} MB.",
            "validation_error",
        )
    return extension


def create_document(user, uploaded_file):
    """Save the upload and start background processing."""
    extension = validate_upload(uploaded_file)
    filename = Path(uploaded_file.name).name[:255]
    with transaction.atomic():
        document = Document.objects.create(
            user=user,
            file=uploaded_file,
            filename=filename,
            content_type=ALLOWED_EXTENSIONS[extension],
            size_bytes=uploaded_file.size,
            status=Document.STATUS_PROCESSING,
        )
        run_in_background(process_document, document.id, task_name=f"kb-process-{document.id}")
    return document


def get_user_document(user, document_id):
    try:
        return Document.objects.get(id=document_id, user=user)
    except Document.DoesNotExist as exc:
        raise KnowledgeServiceError("Document not found.", "not_found") from exc


def delete_document(user, document_id):
    """Delete vectors, the stored file and the row.

    Vectors are removed first; if Pinecone fails the document is kept so the
    user can retry and no orphaned vectors remain searchable.
    """
    document = get_user_document(user, document_id)
    if document.chunk_count:
        try:
            delete_document_vectors(
                user_id=user.id,
                document_id=document.id,
                chunk_count=document.chunk_count,
            )
        except AIServiceError as exc:
            raise KnowledgeServiceError(
                "Could not remove this document from the search index. Try again.",
                "vector_store_error",
            ) from exc
    # A document still processing cleans up its own vectors when it notices the
    # row is gone (see processing_service).
    _delete_file(document)
    document.delete()


def user_has_ready_documents(user_id):
    return Document.objects.filter(user_id=user_id, status=Document.STATUS_READY).exists()


def _delete_file(document):
    if not document.file:
        return
    try:
        document.file.delete(save=False)
    except OSError:
        logger.warning("Could not delete file for document %s", document.id)
