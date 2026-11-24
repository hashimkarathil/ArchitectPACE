from django.contrib import admin

from .models import ActivityLog


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):

    list_display = (
        'user',
        'action',
        'description',
        'project',
        'created_at',
        'ip_address',
    )

    list_filter = (
        'action',
        'created_at',
        'project',
    )

    search_fields = (
        'user__username',
        'description',
        'project__name',
        'project__project_code',
        'ip_address',
    )

    ordering = (
        '-created_at',
    )

    readonly_fields = (
        'user',
        'action',
        'description',
        'project',
        'created_at',
        'ip_address',
    )