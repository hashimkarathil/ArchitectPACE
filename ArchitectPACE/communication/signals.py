from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Message, MessageRead
from notifications.models import Notification


@receiver(post_save, sender=Message)
def create_message_notification(
    sender,
    instance,
    created,
    **kwargs
):

    if not created:
        return

    project = instance.project
    sender_user = instance.sender

    # Client sent the message
    client_user = project.client.user

    if sender_user == client_user:

        # Find all active staff assigned to this project
        assignments = project.assignments.filter(
            is_active=True
        ).select_related(
            'user',
            'role'
        )

        for assignment in assignments:

            recipient = assignment.user

            # Don't notify the sender
            if recipient == sender_user:
                continue

            # Create individual read status
            MessageRead.objects.create(
                message=instance,
                user=recipient,
                is_read=False
            )

            # Create notification
            Notification.objects.create(
                recipient=recipient,
                title="New Message from Client",
                message=(
                    f"You have a new message from "
                    f"{sender_user.username} "
                    f"for project "
                    f"{project.project_code}."
                ),
                notification_type="message",
            )

    else:

        # Staff sent the message
        # Notify the project client

        if client_user != sender_user:

            # Create individual read status
            MessageRead.objects.create(
                message=instance,
                user=client_user,
                is_read=False
            )

            # Create notification
            Notification.objects.create(
                recipient=client_user,
                title="New Message from Project Team",
                message=(
                    f"You have a new message from "
                    f"{sender_user.username} "
                    f"for project "
                    f"{project.project_code}."
                ),
                notification_type="message",
            )