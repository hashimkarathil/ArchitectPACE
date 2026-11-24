from django.contrib import admin

from .models import Message


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):

    list_display = (
        'project',
        'sender',
        'message_preview',
        'sent_at',
        'is_read',
        'is_active',
    )

    list_filter = (
        'project',
        'is_read',
        'is_active',
        'sent_at',
    )

    search_fields = (
        'message',
        'sender__username',
        'project__name',
        'project__project_code',
    )

    ordering = (
        '-sent_at',
    )

    readonly_fields = (
        'sent_at',
    )

    def message_preview(self, obj):
        if len(obj.message) > 50:
            return obj.message[:50] + '...'
        return obj.message

    message_preview.short_description = 'Message'