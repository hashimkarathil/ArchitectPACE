
from django.db.models import Q

from assignments.models import ProjectAssignment
from communication.models import ProjectChatAccess


def communication_context(request):

    user = request.user

    if not user.is_authenticated:
        return {
            'can_access_communication': False,
        }

    # Admin can always access the Communication module.
    if user.roles.filter(name='Admin').exists():
        return {
            'can_access_communication': True,
        }

    active_project_statuses = [
        'planning',
        'ongoing',
        'on_hold',
        'cancelled',
    ]

    # Project Manager access.
    has_manager_access = ProjectAssignment.objects.filter(
        user=user,
        role__name='Project Manager',
        is_active=True,
        project__status__in=active_project_statuses,
    ).exists()

    # Admin-granted chat membership.
    has_granted_chat_access = ProjectChatAccess.objects.filter(
        user=user,
        is_active=True,
        project__status__in=active_project_statuses,
    ).exists()

    return {
        'can_access_communication': (
            has_manager_access or has_granted_chat_access
        ),
    }
