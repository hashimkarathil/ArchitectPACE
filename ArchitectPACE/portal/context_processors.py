
from clients.models import Client
from projects.models import Project
from notifications.models import Notification


def client_portal_context(request):

    context = {
        'primary_project_id': None,
        'notifications': [],
        'unread_notification_count': 0,
    }

    if not request.user.is_authenticated:
        return context

    try:
        client = request.user.client_profile
    except Client.DoesNotExist:
        return context

    if not client.is_active or client.access_status != 'approved':
        return context

    # First active project for the Messages menu.
    primary_project = Project.objects.filter(
        client=client
    ).exclude(
        status='completed'
    ).order_by('-id').first()

    if primary_project:
        context['primary_project_id'] = primary_project.id

    # Shared notifications for every Client Portal page.
    notification_queryset = Notification.objects.filter(
        recipient=request.user
    )

    context['unread_notification_count'] = notification_queryset.filter(
        is_read=False
    ).count()

    context['notifications'] = notification_queryset.order_by(
        '-created_at'
    )[:5]

    return context
