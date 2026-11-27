from django.contrib import admin

from social.models import (
    BusinessPortfolio,
    Conversation,
    FacebookAccount,
    FacebookPage,
    Message,
    WebhookEvent,
    WhatsAppPhoneNumber,
)


@admin.register(FacebookAccount)
class FacebookAccountAdmin(admin.ModelAdmin):
    list_display = ("user", "facebook_user_id", "name", "email", "connected_at", "token_expires_at")
    search_fields = ("facebook_user_id", "name", "email", "user__email")
    readonly_fields = ("connected_at",)


@admin.register(FacebookPage)
class FacebookPageAdmin(admin.ModelAdmin):
    list_display = ("name", "page_id", "category", "user", "synced_at")
    search_fields = ("name", "page_id", "user__email")
    readonly_fields = ("synced_at",)


@admin.register(BusinessPortfolio)
class BusinessPortfolioAdmin(admin.ModelAdmin):
    list_display = ("name", "business_id", "user", "synced_at")
    search_fields = ("name", "business_id", "user__email")
    readonly_fields = ("synced_at",)


@admin.register(WhatsAppPhoneNumber)
class WhatsAppPhoneNumberAdmin(admin.ModelAdmin):
    list_display = (
        "display_phone_number",
        "phone_number_id",
        "waba_id",
        "verified_name",
        "quality_rating",
        "user",
        "synced_at",
    )
    search_fields = ("display_phone_number", "phone_number_id", "waba_id", "user__email")
    readonly_fields = ("synced_at",)


@admin.register(WebhookEvent)
class WebhookEventAdmin(admin.ModelAdmin):
    list_display = (
        "object_type",
        "event_kind",
        "field",
        "entry_id",
        "sender_id",
        "received_at",
    )
    search_fields = ("object_type", "event_kind", "field", "entry_id", "sender_id", "message_text")
    readonly_fields = ("received_at",)


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = (
        "participant_id",
        "participant_name",
        "channel",
        "facebook_page",
        "user",
        "last_message_at",
    )
    search_fields = ("participant_id", "participant_name", "facebook_page__page_id", "user__email")
    readonly_fields = ("created_at", "updated_at")


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("conversation", "direction", "status", "text", "created_at")
    search_fields = ("text", "provider_message_id", "conversation__participant_id")
    readonly_fields = ("created_at",)
