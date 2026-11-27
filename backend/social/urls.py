from django.urls import path

from social.views import (
    BusinessPortfolioListView,
    FacebookAccountView,
    FacebookConnectCallbackView,
    FacebookConnectView,
    FacebookDisconnectView,
    FacebookLoginCallbackView,
    FacebookLoginView,
    FacebookPageListView,
    FacebookPageSyncView,
    WhatsAppPhoneNumberListView,
    WhatsAppSyncView,
)
from social.messaging.views import (
    MessengerConversationListView,
    MessengerMessageListCreateView,
    MessengerPageOptionsView,
)
from social.webhooks.views import MetaWebhookView, WebhookEventListView

urlpatterns = [
    path("facebook/login", FacebookLoginView.as_view()),
    path("facebook/login/callback", FacebookLoginCallbackView.as_view()),
    path("facebook/connect", FacebookConnectView.as_view()),
    path("facebook/connect/callback", FacebookConnectCallbackView.as_view()),
    path("facebook/disconnect", FacebookDisconnectView.as_view()),
    path("facebook/account", FacebookAccountView.as_view()),
    path("facebook/pages", FacebookPageListView.as_view()),
    path("facebook/pages/sync", FacebookPageSyncView.as_view()),
    path("facebook/businesses", BusinessPortfolioListView.as_view()),
    path("facebook/whatsapp", WhatsAppPhoneNumberListView.as_view()),
    path("facebook/whatsapp/sync", WhatsAppSyncView.as_view()),
    path("webhooks/meta", MetaWebhookView.as_view()),
    path("webhooks/events", WebhookEventListView.as_view()),
    path("messenger/pages", MessengerPageOptionsView.as_view()),
    path("messenger/conversations", MessengerConversationListView.as_view()),
    path(
        "messenger/conversations/<int:conversation_id>/messages",
        MessengerMessageListCreateView.as_view(),
    ),
]
