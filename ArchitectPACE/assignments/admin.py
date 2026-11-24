from django.contrib import admin
from .models import ProjectAssignment


@admin.register(ProjectAssignment)
class ProjectAssignmentAdmin(admin.ModelAdmin):
    list_display = (
        'project',
        'user',
        'role',
        'is_active',
        'assigned_at',
    )

    list_filter = (
        'role',
        'is_active',
        'project',
    )

    search_fields = (
        'project__name',
        'project__project_code',
        'user__username',
        'user__email',
        'role__name',
    )

    ordering = (
        '-assigned_at',
    )