from urllib.parse import urlencode

from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from social.discovery import sync_facebook_pages, sync_whatsapp_discovery
from social.graph import frontend_redirect
from social.models import BusinessPortfolio, FacebookAccount, FacebookPage, WhatsAppPhoneNumber
from social.serializers import (
    BusinessPortfolioSerializer,
    FacebookAccountSerializer,
    FacebookPageSerializer,
    WhatsAppPhoneNumberSerializer,
)
from social.services import (
    SocialServiceError,
    build_connect_url,
    build_login_url,
    connect_with_facebook_code,
    disconnect_facebook_account,
    login_with_facebook_code,
)


def service_error_response(exc):
    status_code = status.HTTP_400_BAD_REQUEST
    if exc.code == "not_configured":
        status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    elif exc.code == "not_connected":
        status_code = status.HTTP_404_NOT_FOUND
    return Response({"detail": str(exc), "code": exc.code}, status=status_code)


class FacebookLoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        try:
            url = build_login_url()
        except SocialServiceError as exc:
            return service_error_response(exc)
        return Response({"url": url})


class FacebookLoginCallbackView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        if request.GET.get("error"):
            return frontend_redirect("error=access_denied", path="/auth/callback")
        code = request.GET.get("code")
        state = request.GET.get("state")
        if not code or not state:
            return frontend_redirect("error=missing_code", path="/auth/callback")
        try:
            auth_token, _user = login_with_facebook_code(code, state)
        except SocialServiceError as exc:
            return frontend_redirect(f"error={exc.code}", path="/auth/callback")
        return frontend_redirect(urlencode({"token": auth_token}), path="/auth/callback")


class FacebookConnectView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            url = build_connect_url(request.user)
        except SocialServiceError as exc:
            return service_error_response(exc)
        return Response({"url": url})


class FacebookConnectCallbackView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        if request.GET.get("error"):
            return frontend_redirect("error=access_denied", path="/dashboard/connect-facebook")
        code = request.GET.get("code")
        state = request.GET.get("state")
        if not code or not state:
            return frontend_redirect("error=missing_code", path="/dashboard/connect-facebook")
        try:
            connect_with_facebook_code(code, state)
        except SocialServiceError as exc:
            return frontend_redirect(f"error={exc.code}", path="/dashboard/connect-facebook")
        return frontend_redirect("connected=1", path="/dashboard/connect-facebook")


class FacebookAccountView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        account = FacebookAccount.objects.filter(user=request.user).first()
        if account is None:
            return Response({"connected": False})
        return Response(FacebookAccountSerializer(account).data)


class FacebookDisconnectView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            disconnect_facebook_account(request.user)
        except SocialServiceError as exc:
            return service_error_response(exc)
        return Response({"connected": False, "detail": "Facebook integration disconnected."})


class FacebookPageListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        pages = FacebookPage.objects.filter(user=request.user).order_by("name")
        return Response(FacebookPageSerializer(pages, many=True).data)


class FacebookPageSyncView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            pages = sync_facebook_pages(request.user)
        except SocialServiceError as exc:
            return service_error_response(exc)
        return Response(FacebookPageSerializer(pages, many=True).data)


class BusinessPortfolioListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        businesses = BusinessPortfolio.objects.filter(user=request.user).order_by("name")
        return Response(BusinessPortfolioSerializer(businesses, many=True).data)


class WhatsAppPhoneNumberListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        numbers = (
            WhatsAppPhoneNumber.objects.filter(user=request.user)
            .select_related("business")
            .order_by("display_phone_number")
        )
        return Response(WhatsAppPhoneNumberSerializer(numbers, many=True).data)


class WhatsAppSyncView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            result = sync_whatsapp_discovery(request.user)
        except SocialServiceError as exc:
            return service_error_response(exc)
        return Response(
            {
                "businesses": BusinessPortfolioSerializer(result["businesses"], many=True).data,
                "phone_numbers": WhatsAppPhoneNumberSerializer(result["phone_numbers"], many=True).data,
            }
        )
