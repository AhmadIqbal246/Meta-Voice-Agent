from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from ai.services.answer_service import answer_question
from ai.services.business_service import get_business_name
from knowledge.api.serializers import (
    ChatRequestSerializer,
    ChatResponseSerializer,
    DocumentSerializer,
    DocumentUploadSerializer,
)
from knowledge.models import Document
from knowledge.services.document_service import (
    KnowledgeServiceError,
    create_document,
    delete_document,
    get_user_document,
    user_has_ready_documents,
)

ERROR_STATUS = {
    "validation_error": status.HTTP_400_BAD_REQUEST,
    "not_found": status.HTTP_404_NOT_FOUND,
    "vector_store_error": status.HTTP_502_BAD_GATEWAY,
}


def knowledge_error_response(exc):
    status_code = ERROR_STATUS.get(exc.code, status.HTTP_400_BAD_REQUEST)
    return Response({"detail": str(exc), "code": exc.code}, status=status_code)


class DocumentListCreateView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request):
        documents = Document.objects.filter(user=request.user)
        return Response(DocumentSerializer(documents, many=True).data)

    def post(self, request):
        serializer = DocumentUploadSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {"detail": "Choose a non-empty file to upload.", "code": "validation_error"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            document = create_document(request.user, serializer.validated_data["file"])
        except KnowledgeServiceError as exc:
            return knowledge_error_response(exc)
        return Response(DocumentSerializer(document).data, status=status.HTTP_201_CREATED)


class DocumentDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, document_id):
        try:
            document = get_user_document(request.user, document_id)
        except KnowledgeServiceError as exc:
            return knowledge_error_response(exc)
        return Response(DocumentSerializer(document).data)

    def delete(self, request, document_id):
        try:
            delete_document(request.user, document_id)
        except KnowledgeServiceError as exc:
            return knowledge_error_response(exc)
        return Response(status=status.HTTP_204_NO_CONTENT)


class KnowledgeChatView(APIView):
    """Test the text chatbot against the logged-in user's knowledge base."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChatRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        result = answer_question(
            user_id=request.user.id,
            question=data["question"],
            history=data["history"],
            business_name=get_business_name(request.user.id),
        )
        payload = {
            "answer": result.text,
            "sources": result.sources,
            "has_documents": user_has_ready_documents(request.user.id),
            "error": result.used_fallback,
        }
        return Response(ChatResponseSerializer(payload).data)
