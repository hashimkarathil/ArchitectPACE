from django.contrib import admin
from .models import Issue, IssueUpdate


@admin.register(Issue)
class IssueAdmin(admin.ModelAdmin):

    list_display = (
        'title',
        'project',
        'stage',
        'issue_type',
        'priority',
        'status',
        'reported_by',
        'assigned_to',
        'due_date',
        'created_at',
    )

    list_filter = (
        'issue_type',
        'priority',
        'status',
        'project',
        'stage',
        'due_date',
    )

    search_fields = (
        'title',
        'description',
        'resolution',
        'project__name',
        'project__project_code',
        'stage__name',
        'reported_by__username',
        'assigned_to__username',
    )

    ordering = (
        '-created_at',
    )


@admin.register(IssueUpdate)
class IssueUpdateAdmin(admin.ModelAdmin):

    list_display = (
        'issue',
        'status',
        'updated_by',
        'update_date',
        'created_at',
    )

    list_filter = (
        'status',
        'update_date',
        'updated_by',
    )

    search_fields = (
        'issue__title',
        'issue__project__name',
        'remarks',
        'updated_by__username',
    )

    ordering = (
        '-update_date',
        '-created_at',
    )