from django.urls import path

from knowledge.api.views import DocumentDetailView, DocumentListCreateView, KnowledgeChatView

urlpatterns = [
    path("documents", DocumentListCreateView.as_view()),
    path("documents/<int:document_id>", DocumentDetailView.as_view()),
    path("chat", KnowledgeChatView.as_view()),
]
