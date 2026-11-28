from django.conf import settings
from django.db import models


class FacebookAccount(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="facebook_account",
    )
    facebook_user_id = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=255, blank=True)
    email = models.EmailField(blank=True)
    access_token = models.TextField()
    token_expires_at = models.DateTimeField(null=True, blank=True)
    connected_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name or self.facebook_user_id


class FacebookPage(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="facebook_pages",
    )
    facebook_account = models.ForeignKey(
        FacebookAccount,
        on_delete=models.CASCADE,
        related_name="pages",
    )
    page_id = models.CharField(max_length=64)
    name = models.CharField(max_length=255, blank=True)
    category = models.CharField(max_length=255, blank=True)
    page_access_token = models.TextField(blank=True)
    tasks = models.JSONField(default=list, blank=True)
    raw_data = models.JSONField(default=dict, blank=True)
    synced_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "page_id"], name="uniq_user_facebook_page"),
        ]

    def __str__(self):
        return self.name or self.page_id


class BusinessPortfolio(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="business_portfolios",
    )
    facebook_account = models.ForeignKey(
        FacebookAccount,
        on_delete=models.CASCADE,
        related_name="businesses",
    )
    business_id = models.CharField(max_length=64)
    name = models.CharField(max_length=255, blank=True)
    raw_data = models.JSONField(default=dict, blank=True)
    synced_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "business_id"], name="uniq_user_business_portfolio"),
        ]

    def __str__(self):
        return self.name or self.business_id


class WhatsAppPhoneNumber(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="whatsapp_phone_numbers",
    )
    business = models.ForeignKey(
        BusinessPortfolio,
        on_delete=models.CASCADE,
        related_name="whatsapp_phone_numbers",
    )
    waba_id = models.CharField(max_length=64)
    waba_name = models.CharField(max_length=255, blank=True)
    phone_number_id = models.CharField(max_length=64)
    display_phone_number = models.CharField(max_length=64, blank=True)
    verified_name = models.CharField(max_length=255, blank=True)
    quality_rating = models.CharField(max_length=64, blank=True)
    code_verification_status = models.CharField(max_length=64, blank=True)
    raw_data = models.JSONField(default=dict, blank=True)
    synced_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "phone_number_id"],
                name="uniq_user_whatsapp_phone_number",
            ),
        ]

    def __str__(self):
        return self.display_phone_number or self.phone_number_id


class WebhookEvent(models.Model):
    object_type = models.CharField(max_length=64)
    field = models.CharField(max_length=64, blank=True)
    entry_id = models.CharField(max_length=64, blank=True)
    event_kind = models.CharField(max_length=64, blank=True)
    sender_id = models.CharField(max_length=64, blank=True)
    message_text = models.TextField(blank=True)
    payload = models.JSONField(default=dict, blank=True)
    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-received_at"]

    def __str__(self):
        return f"{self.object_type}:{self.event_kind or self.field or 'event'}"


class Conversation(models.Model):
    CHANNEL_MESSENGER = "messenger"
    CHANNEL_WHATSAPP = "whatsapp"
    CHANNEL_CHOICES = (
        (CHANNEL_MESSENGER, "Messenger"),
        (CHANNEL_WHATSAPP, "WhatsApp"),
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="conversations",
    )
    facebook_page = models.ForeignKey(
        FacebookPage,
        on_delete=models.CASCADE,
        related_name="conversations",
        null=True,
        blank=True,
    )
    whatsapp_phone_number = models.ForeignKey(
        WhatsAppPhoneNumber,
        on_delete=models.CASCADE,
        related_name="conversations",
        null=True,
        blank=True,
    )
    channel = models.CharField(max_length=32, choices=CHANNEL_CHOICES, default=CHANNEL_MESSENGER)
    participant_id = models.CharField(max_length=64)
    participant_name = models.CharField(max_length=255, blank=True)
    last_message_text = models.TextField(blank=True)
    last_message_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-last_message_at", "-updated_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "facebook_page", "channel", "participant_id"],
                name="uniq_user_page_channel_participant",
            ),
            models.UniqueConstraint(
                fields=["user", "whatsapp_phone_number", "channel", "participant_id"],
                name="uniq_user_wa_phone_channel_participant",
            ),
        ]

    def __str__(self):
        return self.participant_name or self.participant_id


class Message(models.Model):
    DIRECTION_INBOUND = "inbound"
    DIRECTION_OUTBOUND = "outbound"
    DIRECTION_CHOICES = (
        (DIRECTION_INBOUND, "Inbound"),
        (DIRECTION_OUTBOUND, "Outbound"),
    )
    STATUS_RECEIVED = "received"
    STATUS_SENT = "sent"
    STATUS_DELIVERED = "delivered"
    STATUS_READ = "read"
    STATUS_FAILED = "failed"
    STATUS_CHOICES = (
        (STATUS_RECEIVED, "Received"),
        (STATUS_SENT, "Sent"),
        (STATUS_DELIVERED, "Delivered"),
        (STATUS_READ, "Read"),
        (STATUS_FAILED, "Failed"),
    )
    AI_REPLY_NONE = ""
    AI_REPLY_PROCESSING = "processing"
    AI_REPLY_SENT = "sent"
    AI_REPLY_SKIPPED = "skipped"
    AI_REPLY_FAILED = "failed"
    AI_REPLY_STATUS_CHOICES = (
        (AI_REPLY_NONE, "None"),
        (AI_REPLY_PROCESSING, "Processing"),
        (AI_REPLY_SENT, "Sent"),
        (AI_REPLY_SKIPPED, "Skipped"),
        (AI_REPLY_FAILED, "Failed"),
    )
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    direction = models.CharField(max_length=16, choices=DIRECTION_CHOICES)
    text = models.TextField(blank=True)
    provider_message_id = models.CharField(max_length=128, blank=True)
    status = models.CharField(max_length=32, choices=STATUS_CHOICES, default=STATUS_RECEIVED)
    raw_data = models.JSONField(default=dict, blank=True)
    is_ai_generated = models.BooleanField(default=False)
    # For inbound messages: progress of the automatic AI reply (idempotency guard).
    ai_reply_status = models.CharField(
        max_length=16,
        choices=AI_REPLY_STATUS_CHOICES,
        blank=True,
        default=AI_REPLY_NONE,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return self.text[:40] if self.text else self.provider_message_id or str(self.pk)
