from django.contrib import admin
from .models import DailySiteReport


@admin.register(DailySiteReport)
class DailySiteReportAdmin(admin.ModelAdmin):

    list_display = (
        'project',
        'stage',
        'report_date',
        'progress',
        'workers_count',
        'weather',
        'submitted_by',
        'created_at',
    )

    list_filter = (
        'weather',
        'report_date',
        'project',
        'stage',
    )

    search_fields = (
        'project__name',
        'project__project_code',
        'stage__name',
        'work_completed',
        'issues',
        'remarks',
        'submitted_by__username',
    )

    ordering = (
        '-report_date',
        '-created_at',
    )