from django.contrib import admin
from .models import Project


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = (
        'project_code',
        'name',
        'client',
        'status',
        'progress',
        'start_date',
        'expected_end_date',
    )

    list_filter = (
        'status',
        'start_date',
        'expected_end_date',
    )

    search_fields = (
        'project_code',
        'name',
        'client__user__username',
        'client__company_name',
        'location',
    )

    ordering = (
        '-created_at',
    )