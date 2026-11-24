from django.db import models
from projects.models import Project


class ProjectStage(models.Model):

    STATUS_CHOICES = [
        ('not_started', 'Not Started'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('on_hold', 'On Hold'),
    ]

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='stages'
    )

    name = models.CharField(
        max_length=200
    )

    assigned_users = models.ManyToManyField(
        'identity.User',
        blank=True,
        related_name='assigned_stages'
    )

    description = models.TextField(
        blank=True
    )

    start_date = models.DateField(
        null=True,
        blank=True
    )

    end_date = models.DateField(
        null=True,
        blank=True
    )

    progress = models.PositiveIntegerField(
        default=0
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='not_started'
    )

    order = models.PositiveIntegerField(
        default=1
    )

    client_visible = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.project.name} - {self.name}"


class ProgressUpdate(models.Model):

    stage = models.ForeignKey(
        ProjectStage,
        on_delete=models.CASCADE,
        related_name='progress_updates'
    )

    progress = models.PositiveIntegerField()

    remarks = models.TextField(
        blank=True
    )

    updated_by = models.ForeignKey(
        'identity.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='progress_updates'
    )

    update_date = models.DateField()

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.stage.name} - {self.progress}% - {self.update_date}"

    def save(self, *args, **kwargs):

        super().save(*args, **kwargs)

        self.stage.progress = self.progress

        if self.progress == 100:
            self.stage.status = 'completed'

        elif self.progress > 0:
            self.stage.status = 'in_progress'

        else:
            self.stage.status = 'not_started'

        self.stage.save(
            update_fields=[
                'progress',
                'status',
                'updated_at'
            ]
        )

        self.stage.project.update_progress()