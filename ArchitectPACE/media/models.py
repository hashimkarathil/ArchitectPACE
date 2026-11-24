from django.conf import settings
from django.db import models
from identity.models import Role
from projects.models import Project
from stages.models import ProjectStage
from tasks.models import Task
from reports.models import DailySiteReport

class Media(models.Model):

    MEDIA_TYPE_CHOICES = [
        ('photo', 'Photo'),
        ('2d_drawing', '2D Drawing / Floor Plan'),
        ('video', 'Video'),
        ('3d_image', '3D Image'),
        ('3d_model', '3D Model'),
    ]

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='media'
    )

    allowed_roles = models.ManyToManyField(
        Role,
        blank=True,
        related_name='allowed_media'
    )
    stage = models.ForeignKey(
        ProjectStage,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='media'
    )

    task = models.ForeignKey(
        Task,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='media'
    )

    daily_report = models.ForeignKey(
        DailySiteReport,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='media'
    )

    title = models.CharField(
        max_length=200
    )

    media_type = models.CharField(
        max_length=10,
        choices=MEDIA_TYPE_CHOICES
    )

    file = models.FileField(
        upload_to='project_media/'
    )

    description = models.TextField(
        blank=True
    )

    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='uploaded_media'
    )

    client_visible = models.BooleanField(
        default=False
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return f"{self.project.name} - {self.title}"