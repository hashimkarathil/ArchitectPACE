from django.conf import settings
from django.db import models

from projects.models import Project
from stages.models import ProjectStage
from tasks.models import Task


class Document(models.Model):


    DOCUMENT_TYPE_CHOICES = [
        ('drawing', 'Drawing'),
        ('floor_plan', 'Floor Plan'),
        ('elevation', 'Elevation'),
        ('boq', 'BOQ / Estimate'),
        ('contract', 'Contract'),
        ('approval', 'Approval'),
        ('report', 'Report'),
        ('invoice', 'Invoice'),
        ('other', 'Other'),
    ]


    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='documents'
    )

    stage = models.ForeignKey(
        ProjectStage,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='documents'
    )

    task = models.ForeignKey(
        Task,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='documents'
    )

    title = models.CharField(
        max_length=200
    )

    document_type = models.CharField(
        max_length=20,
        choices=DOCUMENT_TYPE_CHOICES,
        default='other'
    )

    file = models.FileField(
        upload_to='project_documents/'
    )

    description = models.TextField(
        blank=True
    )

    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='uploaded_documents'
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