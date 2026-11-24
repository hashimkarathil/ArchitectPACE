from django.contrib import admin
from .models import Media


@admin.register(Media)
class MediaAdmin(admin.ModelAdmin):

    list_display = (
        'title',
        'project',
        'stage',
        'task',
        'daily_report',
        'media_type',
        'uploaded_by',
        'client_visible',
        'created_at',
    )

    list_filter = (
        'media_type',
        'client_visible',
        'project',
        'stage',
        'daily_report',
        'created_at',
    )

    search_fields = (
        'title',
        'description',
        'project__name',
        'project__project_code',
        'stage__name',
        'task__title',
        'daily_report__remarks',
        'uploaded_by__username',
    )

    ordering = (
        '-created_at',
    )