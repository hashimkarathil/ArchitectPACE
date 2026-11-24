
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render
from django.core.paginator import Paginator
from accounts.permissions import get_user_permissions
from accounts.views import is_staff_user
from .models import ActivityLog


@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
def activity_history(request):

    is_admin = request.user.roles.filter(
        name='Admin'
    ).exists()

    if not is_admin:
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied

    activities = ActivityLog.objects.select_related(
        'user',
        'project'
    ).all()

    search = request.GET.get('search', '').strip()
    action = request.GET.get('action', '').strip()

    if search:
        from django.db.models import Q

        activities = activities.filter(
            Q(description__icontains=search) |
            Q(user__username__icontains=search) |
            Q(project__name__icontains=search)
        )

    if action:
        activities = activities.filter(action=action)

    paginator = Paginator(activities, 20)

    page_number = request.GET.get('page')
    activities_page = paginator.get_page(page_number)

    context = {
        'activities': activities_page,
        'total_activities': paginator.count,
        'search': search,
        'selected_action': action,
        'action_choices': ActivityLog.ACTION_CHOICES,
        'active_nav': 'activity',
        'dashboard_title': 'Activity History',
        'permissions': get_user_permissions(request.user),
    }

    return render(
        request,
        'activity/activity_history.html',
        context
    )
