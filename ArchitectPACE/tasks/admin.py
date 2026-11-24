from django.contrib import admin
from .models import Task, TaskProgressUpdate


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'project',
        'stage',
        'assigned_to',
        'priority',
        'status',
        'progress',
        'due_date',
    )

    list_filter = (
        'priority',
        'status',
        'project',
        'stage',
    )

    search_fields = (
        'title',
        'description',
        'project__name',
        'project__project_code',
        'assigned_to__username',
        'assigned_to__email',
    )

    ordering = (
        'status',
        'due_date',
    )


@admin.register(TaskProgressUpdate)
class TaskProgressUpdateAdmin(admin.ModelAdmin):
    list_display = (
        'task',
        'progress',
        'update_date',
        'updated_by',
        'created_at',
    )

    list_filter = (
        'update_date',
        'task__project',
    )

    search_fields = (
        'task__title',
        'task__project__name',
        'remarks',
        'updated_by__username',
    )

    ordering = (
        '-update_date',
    )