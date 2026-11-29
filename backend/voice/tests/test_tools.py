from unittest.mock import patch

from asgiref.sync import async_to_sync
from django.test import SimpleTestCase

from ai.exceptions import AIServiceError
from ai.services.retrieval_service import RetrievedChunk
from voice.tools import (
    ACTION_END_CALL,
    ACTION_TRANSFER_CALL,
    TOOLS,
    ToolContext,
    dispatch,
    get_tool_declarations,
)

CONTEXT = ToolContext(user_id=9, transfer_number="+923001234567")


def run(name, args, context=CONTEXT):
    return async_to_sync(dispatch)(name, args, context)


class VoiceToolTests(SimpleTestCase):
    def test_exactly_three_tools_are_declared(self):
        self.assertEqual(set(TOOLS), {"search_knowledge_base", "end_call", "transfer_call"})
        declarations = get_tool_declarations()[0].function_declarations
        self.assertEqual({item.name for item in declarations}, set(TOOLS))

    @patch("voice.tools.search_knowledge_base.retrieve")
    def test_search_is_scoped_to_caller(self, retrieve):
        retrieve.return_value = [RetrievedChunk(text="Open 9-5", filename="hours.txt", document_id=1, score=0.9)]
        result = run("search_knowledge_base", {"query": "opening hours"})
        retrieve.assert_called_once_with(9, "opening hours")
        self.assertEqual(result.response["results"], [{"text": "Open 9-5", "source": "hours.txt"}])
        self.assertIsNone(result.action)

    @patch("voice.tools.search_knowledge_base.retrieve", return_value=[])
    def test_search_with_no_results_tells_model(self, _retrieve):
        result = run("search_knowledge_base", {"query": "cars"})
        self.assertEqual(result.response["results"], [])
        self.assertIn("No relevant information", result.response["note"])

    @patch("voice.tools.search_knowledge_base.retrieve", side_effect=AIServiceError("down"))
    def test_search_failure_returns_error_not_exception(self, _retrieve):
        result = run("search_knowledge_base", {"query": "hours"})
        self.assertIn("error", result.response)

    def test_end_call_requests_end(self):
        self.assertEqual(run("end_call", {}).action, ACTION_END_CALL)

    def test_transfer_call_requests_transfer(self):
        self.assertEqual(run("transfer_call", {"reason": "manager"}).action, ACTION_TRANSFER_CALL)

    def test_transfer_without_number_is_refused(self):
        result = run("transfer_call", {}, ToolContext(user_id=9, transfer_number=""))
        self.assertIsNone(result.action)
        self.assertIn("error", result.response)

    def test_unknown_tool(self):
        result = run("delete_everything", {})
        self.assertIn("error", result.response)
