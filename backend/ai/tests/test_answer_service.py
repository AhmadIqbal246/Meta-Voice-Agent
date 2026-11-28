from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase, override_settings

from ai.exceptions import AIServiceError
from ai.services.answer_service import FALLBACK_ANSWER, _build_contents, answer_question
from ai.services.retrieval_service import RetrievedChunk, retrieve
from ai.services.vector_store_service import VectorMatch, namespace_for_user


def chunk(text="Open 9-5", filename="hours.txt"):
    return RetrievedChunk(text=text, filename=filename, document_id=1, score=0.9)


@override_settings(RAG_HISTORY_MESSAGES=6, GEMINI_CHAT_THINKING_BUDGET=None)
class AnswerServiceTests(SimpleTestCase):
    @patch("ai.services.answer_service.get_gemini_client")
    @patch("ai.services.answer_service.retrieve")
    def test_answer_uses_context_and_returns_sources(self, retrieve_mock, client_mock):
        retrieve_mock.return_value = [chunk(), chunk(filename="hours.txt"), chunk(filename="faq.pdf")]
        generate = client_mock.return_value.models.generate_content
        generate.return_value = SimpleNamespace(text=" We open at 9am. ")

        result = answer_question(user_id=7, question="When do you open?", business_name="Cafe")

        self.assertEqual(result.text, "We open at 9am.")
        self.assertEqual(result.sources, ["hours.txt", "faq.pdf"])
        self.assertFalse(result.used_fallback)
        retrieve_mock.assert_called_once_with(7, "When do you open?")
        config = generate.call_args.kwargs["config"]
        self.assertIn("Open 9-5", config.system_instruction)
        self.assertIn("Cafe", config.system_instruction)

    @patch("ai.services.answer_service.get_gemini_client")
    @patch("ai.services.answer_service.retrieve", return_value=[])
    def test_no_context_still_calls_model_with_placeholder(self, _retrieve, client_mock):
        generate = client_mock.return_value.models.generate_content
        generate.return_value = SimpleNamespace(text="I don't have that information.")
        result = answer_question(user_id=1, question="Do you sell cars?", business_name="Cafe")
        self.assertEqual(result.sources, [])
        self.assertIn("No relevant business information", generate.call_args.kwargs["config"].system_instruction)

    @patch("ai.services.answer_service.retrieve", side_effect=AIServiceError("down", "vector_store_error"))
    def test_failure_returns_fallback(self, _retrieve):
        result = answer_question(user_id=1, question="Hi", business_name="Cafe")
        self.assertEqual(result.text, FALLBACK_ANSWER)
        self.assertTrue(result.used_fallback)
        self.assertEqual(result.error_code, "vector_store_error")

    @patch("ai.services.answer_service.get_gemini_client")
    @patch("ai.services.answer_service.retrieve", return_value=[])
    def test_empty_model_response_returns_fallback(self, _retrieve, client_mock):
        client_mock.return_value.models.generate_content.return_value = SimpleNamespace(text=None)
        result = answer_question(user_id=1, question="Hi", business_name="Cafe")
        self.assertTrue(result.used_fallback)

    def test_build_contents_normalises_roles(self):
        history = [
            {"role": "assistant", "text": "Welcome!"},  # leading model turn is dropped
            {"role": "user", "text": "Hi"},
            {"role": "user", "text": "Are you open?"},  # merged with previous user turn
            {"role": "assistant", "text": "Yes."},
        ]
        contents = _build_contents(history, "What time?")
        self.assertEqual([item.role for item in contents], ["user", "model", "user"])
        self.assertEqual(contents[0].parts[0].text, "Hi\nAre you open?")
        self.assertEqual(contents[-1].parts[0].text, "What time?")


@override_settings(RAG_TOP_K=5, RAG_MIN_SCORE=0.5)
class RetrievalServiceTests(SimpleTestCase):
    @patch("ai.services.retrieval_service.query_user_vectors")
    @patch("ai.services.retrieval_service.embed_query", return_value=[0.1, 0.2])
    def test_filters_low_scores_and_scopes_user(self, _embed, query):
        query.return_value = [
            VectorMatch(id="doc1-0", score=0.8, metadata={"text": "Open 9-5", "filename": "a.txt", "document_id": 1}),
            VectorMatch(id="doc1-1", score=0.3, metadata={"text": "Noise", "filename": "a.txt", "document_id": 1}),
        ]
        chunks = retrieve(42, "hours")
        self.assertEqual([c.text for c in chunks], ["Open 9-5"])
        self.assertEqual(query.call_args.kwargs["user_id"], 42)

    def test_empty_query_returns_nothing(self):
        self.assertEqual(retrieve(1, "  "), [])

    def test_namespace_is_per_user(self):
        self.assertEqual(namespace_for_user(5), "user_5")


class FakeModel:
    def __init__(self, dimension=3):
        self.dimension = dimension
        self.calls = []

    def encode(self, texts, **kwargs):
        import numpy as np

        self.calls.append((list(texts), kwargs))
        return np.ones((len(texts), self.dimension), dtype="float32")


@override_settings(
    EMBEDDING_DIMENSION=3,
    EMBEDDING_BATCH_SIZE=2,
    EMBEDDING_QUERY_INSTRUCTION="Represent this sentence for searching relevant passages:",
)
class EmbeddingServiceTests(SimpleTestCase):
    @patch("ai.services.embedding_service.get_embedding_model")
    def test_documents_are_normalised_without_prefix(self, get_model):
        from ai.services.embedding_service import embed_documents

        model = FakeModel()
        get_model.return_value = model
        vectors = embed_documents(["a", "b", "c"])
        self.assertEqual(len(vectors), 3)
        texts, kwargs = model.calls[0]
        self.assertEqual(texts, ["a", "b", "c"])
        self.assertIsNone(kwargs["prompt"])
        self.assertTrue(kwargs["normalize_embeddings"])
        self.assertEqual(kwargs["batch_size"], 2)

    @patch("ai.services.embedding_service.get_embedding_model")
    def test_query_gets_bge_instruction_prefix(self, get_model):
        from ai.services.embedding_service import embed_query

        model = FakeModel()
        get_model.return_value = model
        embed_query("opening hours")
        self.assertEqual(
            model.calls[0][1]["prompt"],
            "Represent this sentence for searching relevant passages: ",
        )

    @patch("ai.services.embedding_service.get_embedding_model")
    def test_wrong_dimension_raises(self, get_model):
        from ai.services.embedding_service import embed_query

        get_model.return_value = FakeModel(dimension=5)
        with self.assertRaises(AIServiceError):
            embed_query("hi")

    @patch("ai.services.embedding_service.get_embedding_model")
    def test_model_failure_raises_service_error(self, get_model):
        from ai.services.embedding_service import embed_documents

        get_model.return_value.encode.side_effect = RuntimeError("boom")
        with self.assertRaises(AIServiceError):
            embed_documents(["a"])
