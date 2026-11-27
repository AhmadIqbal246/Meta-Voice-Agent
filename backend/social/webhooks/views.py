import json

from django.http import HttpResponse
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from social.models import WebhookEvent
from social.serializers import WebhookEventSerializer
from social.webhooks.handlers import persist_webhook_payload
from social.webhooks.verify import verify_request_signature, verify_subscription_challenge


class MetaWebhookView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        challenge = verify_subscription_challenge(
            request.query_params.get("hub.mode"),
            request.query_params.get("hub.verify_token"),
            request.query_params.get("hub.challenge"),
        )
        if challenge is None:
            return Response(
                {"detail": "Webhook verification failed.", "code": "webhook_verify_failed"},
                status=status.HTTP_403_FORBIDDEN,
            )
        return HttpResponse(challenge, content_type="text/plain")

    def post(self, request):
        raw_body = request.body or b""
        signature = request.headers.get("X-Hub-Signature-256", "")
        if not verify_request_signature(raw_body, signature):
            return Response(
                {"detail": "Invalid webhook signature.", "code": "invalid_signature"},
                status=status.HTTP_403_FORBIDDEN,
            )
        payload = request.data
        if isinstance(payload, str):
            try:
                payload = json.loads(payload)
            except json.JSONDecodeError:
                payload = {"raw": payload}
        persist_webhook_payload(payload if isinstance(payload, dict) else {"raw": payload})
        return Response({"status": "ok"}, status=status.HTTP_200_OK)


class WebhookEventListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        events = WebhookEvent.objects.all()[:100]
        return Response(WebhookEventSerializer(events, many=True).data)
