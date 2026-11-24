from django.contrib import admin
from .models import Document


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):

    list_display = (
        'title',
        'project',
        'stage',
        'task',
        'document_type',
        'uploaded_by',
        'client_visible',
        'created_at',
    )

    list_filter = (
        'document_type',
        'client_visible',
        'project',
        'stage',
        'created_at',
    )

    search_fields = (
        'title',
        'description',
        'project__name',
        'project__project_code',
        'stage__name',
        'task__title',
        'uploaded_by__username',
    )

    ordering = (
        '-created_at',
    )