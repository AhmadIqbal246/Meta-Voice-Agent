from rest_framework import serializers

from social.models import (
    BusinessPortfolio,
    Conversation,
    FacebookAccount,
    FacebookPage,
    Message,
    WebhookEvent,
    WhatsAppPhoneNumber,
)


class FacebookAccountSerializer(serializers.ModelSerializer):
    connected = serializers.SerializerMethodField()

    class Meta:
        model = FacebookAccount
        fields = (
            "connected",
            "facebook_user_id",
            "name",
            "email",
            "connected_at",
            "token_expires_at",
        )

    def get_connected(self, _obj):
        return True


class FacebookPageSerializer(serializers.ModelSerializer):
    class Meta:
        model = FacebookPage
        fields = (
            "id",
            "page_id",
            "name",
            "category",
            "tasks",
            "synced_at",
        )


class BusinessPortfolioSerializer(serializers.ModelSerializer):
    class Meta:
        model = BusinessPortfolio
        fields = (
            "id",
            "business_id",
            "name",
            "synced_at",
        )


class WhatsAppPhoneNumberSerializer(serializers.ModelSerializer):
    business_id = serializers.CharField(source="business.business_id", read_only=True)
    business_name = serializers.CharField(source="business.name", read_only=True)

    class Meta:
        model = WhatsAppPhoneNumber
        fields = (
            "id",
            "business_id",
            "business_name",
            "waba_id",
            "waba_name",
            "phone_number_id",
            "display_phone_number",
            "verified_name",
            "quality_rating",
            "code_verification_status",
            "synced_at",
        )


class WebhookEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = WebhookEvent
        fields = (
            "id",
            "object_type",
            "field",
            "entry_id",
            "event_kind",
            "sender_id",
            "message_text",
            "payload",
            "received_at",
        )


class ConversationSerializer(serializers.ModelSerializer):
    page_id = serializers.CharField(source="facebook_page.page_id", read_only=True)
    page_name = serializers.CharField(source="facebook_page.name", read_only=True)

    class Meta:
        model = Conversation
        fields = (
            "id",
            "channel",
            "page_id",
            "page_name",
            "participant_id",
            "participant_name",
            "last_message_text",
            "last_message_at",
            "created_at",
            "updated_at",
        )


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = (
            "id",
            "direction",
            "text",
            "provider_message_id",
            "status",
            "is_ai_generated",
            "created_at",
        )
