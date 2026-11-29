from rest_framework import serializers

from ai.services.answer_service import MAX_QUESTION_CHARS, ROLE_ASSISTANT, ROLE_USER
from knowledge.models import Document

MAX_CHAT_HISTORY_ITEMS = 20


class DocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = (
            "id",
            "filename",
            "content_type",
            "size_bytes",
            "status",
            "chunk_count",
            "error_message",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class DocumentUploadSerializer(serializers.Serializer):
    file = serializers.FileField(allow_empty_file=False)


class ChatHistoryItemSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=(ROLE_USER, ROLE_ASSISTANT))
    text = serializers.CharField(max_length=MAX_QUESTION_CHARS, trim_whitespace=True)


class ChatRequestSerializer(serializers.Serializer):
    question = serializers.CharField(max_length=MAX_QUESTION_CHARS, trim_whitespace=True)
    history = ChatHistoryItemSerializer(many=True, required=False, default=list)

    def validate_history(self, value):
        return value[-MAX_CHAT_HISTORY_ITEMS:]


class ChatResponseSerializer(serializers.Serializer):
    answer = serializers.CharField()
    sources = serializers.ListField(child=serializers.CharField())
    has_documents = serializers.BooleanField()
    error = serializers.BooleanField()
