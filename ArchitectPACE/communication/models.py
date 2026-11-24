from django.conf import settings
from django.db import models

from projects.models import Project


class Message(models.Model):

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='messages'
    )

    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_messages'
    )

    message = models.TextField()

    attachment = models.FileField(
        upload_to='communication/',
        blank=True,
        null=True
    )

    sent_at = models.DateTimeField(
        auto_now_add=True
    )

    is_read = models.BooleanField(
        default=False
    )

    is_active = models.BooleanField(
        default=True
    )

    def __str__(self):
        return f"{self.sender.username} - {self.project.project_code}"


class MessageRead(models.Model):

    message = models.ForeignKey(
        Message,
        on_delete=models.CASCADE,
        related_name='read_statuses'
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='message_read_statuses'
    )

    is_read = models.BooleanField(
        default=False
    )

    read_at = models.DateTimeField(
        null=True,
        blank=True
    )

    class Meta:
        unique_together = ('message', 'user')

    def __str__(self):
        return f"{self.user.username} - {self.message.id} - {self.is_read}"


class ProjectChatAccess(models.Model):

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='chat_accesses'
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='project_chat_accesses'
    )

    granted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='granted_chat_accesses'
    )

    granted_at = models.DateTimeField(
        auto_now_add=True
    )

    is_active = models.BooleanField(
        default=True
    )

    class Meta:
        unique_together = ('project', 'user')
        verbose_name = 'Project Chat Access'
        verbose_name_plural = 'Project Chat Accesses'

    def __str__(self):
        return (
            f"{self.user.username} - "
            f"{self.project.name} - Chat Access"
        )