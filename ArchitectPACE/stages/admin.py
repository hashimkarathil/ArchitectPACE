from django.contrib import admin
from .models import ProjectStage, ProgressUpdate


@admin.register(ProjectStage)
class ProjectStageAdmin(admin.ModelAdmin):
    list_display = (
        'project',
        'name',
        'status',
        'progress',
        'start_date',
        'end_date',
        'order',
        'client_visible',
    )

    list_filter = (
        'status',
        'client_visible',
        'project',
    )

    search_fields = (
        'name',
        'project__name',
        'project__project_code',
    )

    filter_horizontal = (
        'assigned_users',
    )

    ordering = (
        'project',
        'order',
    )

@admin.register(ProgressUpdate)
class ProgressUpdateAdmin(admin.ModelAdmin):
    list_display = (
        'stage',
        'progress',
        'update_date',
        'updated_by',
        'created_at',
    )

    list_filter = (
        'update_date',
        'stage__project',
    )

    search_fields = (
        'stage__name',
        'stage__project__name',
        'remarks',
        'updated_by__username',
    )

    ordering = (
        '-update_date',
    )