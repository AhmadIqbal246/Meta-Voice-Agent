from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from social.messaging.services import send_messenger_text
from social.models import Conversation, FacebookPage, Message
from social.serializers import ConversationSerializer, MessageSerializer
from social.services import SocialServiceError


def service_error_response(exc):
    status_code = status.HTTP_400_BAD_REQUEST
    if exc.code == "not_found":
        status_code = status.HTTP_404_NOT_FOUND
    elif exc.code == "not_connected":
        status_code = status.HTTP_409_CONFLICT
    elif exc.code == "send_failed":
        status_code = status.HTTP_502_BAD_GATEWAY
    return Response({"detail": str(exc), "code": exc.code}, status=status_code)


class MessengerConversationListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        page_id = (request.query_params.get("page_id") or "").strip()
        queryset = Conversation.objects.filter(
            user=request.user,
            channel=Conversation.CHANNEL_MESSENGER,
        ).select_related("facebook_page")
        if page_id:
            queryset = queryset.filter(facebook_page__page_id=page_id)
        return Response(ConversationSerializer(queryset, many=True).data)


class MessengerMessageListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, conversation_id):
        try:
            conversation = Conversation.objects.get(
                id=conversation_id,
                user=request.user,
                channel=Conversation.CHANNEL_MESSENGER,
            )
        except Conversation.DoesNotExist:
            return Response(
                {"detail": "Conversation not found.", "code": "not_found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        messages = Message.objects.filter(conversation=conversation).order_by("created_at")
        return Response(MessageSerializer(messages, many=True).data)

    def post(self, request, conversation_id):
        text = request.data.get("text", "")
        try:
            message = send_messenger_text(request.user, conversation_id, text)
        except SocialServiceError as exc:
            return service_error_response(exc)
        return Response(MessageSerializer(message).data, status=status.HTTP_201_CREATED)


class MessengerPageOptionsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        pages = FacebookPage.objects.filter(user=request.user).order_by("name")
        data = [
            {
                "id": page.id,
                "page_id": page.page_id,
                "name": page.name,
                "category": page.category,
            }
            for page in pages
        ]
        return Response(data)
