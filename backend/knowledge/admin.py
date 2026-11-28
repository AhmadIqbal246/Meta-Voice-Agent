from django.contrib import admin

from knowledge.models import Document


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ("id", "filename", "user", "status", "chunk_count", "created_at")
    list_filter = ("status",)
    search_fields = ("filename", "user__username")
    readonly_fields = ("created_at", "updated_at")
