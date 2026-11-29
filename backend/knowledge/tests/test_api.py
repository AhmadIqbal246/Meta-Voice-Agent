import shutil
import tempfile
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from ai.exceptions import AIServiceError
from ai.services.answer_service import AnswerResult
from knowledge.models import Document

TEMP_MEDIA = tempfile.mkdtemp()
TEXT = b"Our shop is open Monday to Friday from 9am to 5pm. Refunds are accepted within 30 days."


def fake_embeddings(texts):
    return [[0.1] * 8 for _ in texts]


@override_settings(MEDIA_ROOT=TEMP_MEDIA, BACKGROUND_TASKS_SYNC=True, KB_MAX_UPLOAD_MB=1)
@patch("knowledge.services.processing_service.upsert_document_chunks")
@patch("knowledge.services.processing_service.embed_documents", side_effect=fake_embeddings)
class KnowledgeApiTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.user = User.objects.create_user(username="owner", password="pass12345")
        self.other = User.objects.create_user(username="other", password="pass12345")
        self.client = self._client_for(self.user)

    def _client_for(self, user):
        client = APIClient()
        token = Token.objects.create(user=user)
        client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        return client

    def _upload(self, client, name="info.txt", content=TEXT):
        return client.post(
            "/api/knowledge/documents",
            {"file": SimpleUploadedFile(name, content)},
            format="multipart",
        )

    def test_requires_authentication(self, _embed, _upsert):
        response = APIClient().get("/api/knowledge/documents")
        self.assertEqual(response.status_code, 401)

    def test_upload_txt_becomes_ready(self, _embed, upsert):
        response = self._upload(self.client)
        self.assertEqual(response.status_code, 201)
        document = Document.objects.get(id=response.data["id"])
        self.assertEqual(document.status, Document.STATUS_READY)
        self.assertGreater(document.chunk_count, 0)
        kwargs = upsert.call_args.kwargs
        self.assertEqual(kwargs["user_id"], self.user.id)
        self.assertEqual(kwargs["document_id"], document.id)
        self.assertEqual(kwargs["filename"], "info.txt")

    def test_rejects_unsupported_type(self, _embed, _upsert):
        response = self._upload(self.client, name="photo.png")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Document.objects.count(), 0)

    def test_rejects_too_large_file(self, _embed, _upsert):
        response = self._upload(self.client, content=b"a" * (1024 * 1024 + 1))
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Document.objects.count(), 0)

    def test_rejects_missing_file(self, _embed, _upsert):
        response = self.client.post("/api/knowledge/documents", {}, format="multipart")
        self.assertEqual(response.status_code, 400)

    def test_empty_text_document_fails_with_message(self, _embed, _upsert):
        response = self._upload(self.client, content=b"   \n  ")
        document = Document.objects.get(id=response.data["id"])
        self.assertEqual(document.status, Document.STATUS_FAILED)
        self.assertIn("No extractable text", document.error_message)

    def test_embedding_failure_marks_failed(self, embed, _upsert):
        embed.side_effect = AIServiceError("quota", "embedding_failed")
        with patch("knowledge.services.processing_service.delete_document_vectors") as cleanup:
            response = self._upload(self.client)
        document = Document.objects.get(id=response.data["id"])
        self.assertEqual(document.status, Document.STATUS_FAILED)
        self.assertEqual(document.chunk_count, 0)
        cleanup.assert_called_once()

    def test_list_only_own_documents(self, _embed, _upsert):
        self._upload(self.client)
        self._upload(self._client_for(self.other), name="other.txt")
        response = self.client.get("/api/knowledge/documents")
        self.assertEqual([item["filename"] for item in response.data], ["info.txt"])

    def test_cannot_access_or_delete_other_users_document(self, _embed, _upsert):
        other_doc_id = self._upload(self._client_for(self.other), name="other.txt").data["id"]
        self.assertEqual(self.client.get(f"/api/knowledge/documents/{other_doc_id}").status_code, 404)
        self.assertEqual(
            self.client.delete(f"/api/knowledge/documents/{other_doc_id}").status_code, 404
        )
        self.assertTrue(Document.objects.filter(id=other_doc_id).exists())

    @patch("knowledge.services.document_service.delete_document_vectors")
    def test_delete_removes_vectors_and_row(self, delete_vectors, _embed, _upsert):
        document_id = self._upload(self.client).data["id"]
        chunk_count = Document.objects.get(id=document_id).chunk_count
        response = self.client.delete(f"/api/knowledge/documents/{document_id}")
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Document.objects.filter(id=document_id).exists())
        delete_vectors.assert_called_once_with(
            user_id=self.user.id, document_id=document_id, chunk_count=chunk_count
        )

    @patch(
        "knowledge.services.document_service.delete_document_vectors",
        side_effect=AIServiceError("down", "vector_store_error"),
    )
    def test_delete_keeps_document_if_pinecone_fails(self, _delete, _embed, _upsert):
        document_id = self._upload(self.client).data["id"]
        response = self.client.delete(f"/api/knowledge/documents/{document_id}")
        self.assertEqual(response.status_code, 502)
        self.assertTrue(Document.objects.filter(id=document_id).exists())

    @patch("knowledge.api.views.answer_question")
    def test_chat_returns_answer_and_sources(self, answer, _embed, _upsert):
        answer.return_value = AnswerResult(text="We open at 9am.", sources=["info.txt"])
        response = self.client.post(
            "/api/knowledge/chat",
            {"question": "When do you open?", "history": [{"role": "user", "text": "hi"}]},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["answer"], "We open at 9am.")
        self.assertEqual(response.data["sources"], ["info.txt"])
        self.assertFalse(response.data["has_documents"])
        self.assertEqual(answer.call_args.kwargs["user_id"], self.user.id)

    def test_chat_validates_question(self, _embed, _upsert):
        response = self.client.post("/api/knowledge/chat", {"question": ""}, format="json")
        self.assertEqual(response.status_code, 400)
