from django.conf import settings
from django.db import models
from django.core.exceptions import ValidationError
from projects.models import Project
from stages.models import ProjectStage


class Task(models.Model):

    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ]

    STATUS_CHOICES = [
        ('todo', 'To Do'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('on_hold', 'On Hold'),
    ]

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='tasks'
    )

    stage = models.ForeignKey(
        ProjectStage,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tasks'
    )

    title = models.CharField(
        max_length=200
    )

    description = models.TextField(
        blank=True
    )

    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_tasks'
    )

    priority = models.CharField(
        max_length=10,
        choices=PRIORITY_CHOICES,
        default='medium'
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='todo'
    )

    progress = models.PositiveIntegerField(
        default=0
    )

    start_date = models.DateField(
        null=True,
        blank=True
    )

    due_date = models.DateField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def save(self, *args, **kwargs):

        if not 0 <= self.progress <= 100:
            raise ValidationError(
                "Task progress must be between 0 and 100."
            )

        # Automatically maintain task status
        if self.status != 'on_hold':

            if self.progress == 100:
                self.status = 'completed'

            elif self.progress > 0:
                self.status = 'in_progress'

            else:
                self.status = 'todo'

        super().save(*args, **kwargs)


    def __str__(self):
        return self.title


class TaskProgressUpdate(models.Model):

    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name='progress_updates'
    )

    progress = models.PositiveIntegerField()

    remarks = models.TextField(
        blank=True
    )

    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='task_progress_updates'
    )

    update_date = models.DateField()

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = ['-update_date', '-created_at']

    def __str__(self):
        return (
            f"{self.task.title} - "
            f"{self.progress}% - "
            f"{self.update_date}"
        )

    def save(self, *args, **kwargs):

        if not 0 <= self.progress <= 100:
            raise ValidationError(
                "Progress must be between 0 and 100."
            )

        super().save(*args, **kwargs)

        # Update the parent task's progress
        self.task.progress = self.progress

        # Preserve On Hold status
        if self.task.status != 'on_hold':

            if self.progress == 100:
                self.task.status = 'completed'

            elif self.progress > 0:
                self.task.status = 'in_progress'

            else:
                self.task.status = 'todo'

        self.task.save(
            update_fields=[
                'progress',
                'status',
                'updated_at'
            ]
        )