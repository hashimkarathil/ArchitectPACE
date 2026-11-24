from django.conf import settings
from django.db import models

from projects.models import Project
from identity.models import Role


class ProjectAssignment(models.Model):

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='assignments'
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='project_assignments'
    )

    role = models.ForeignKey(
        Role,
        on_delete=models.PROTECT,
        related_name='project_assignments'
    )

    assigned_at = models.DateTimeField(
        auto_now_add=True
    )

    is_active = models.BooleanField(
        default=True
    )

    notes = models.TextField(
        blank=True
    )

    def __str__(self):
        return (
            f"{self.user.username} - "
            f"{self.role.name} - "
            f"{self.project.name}"
        )