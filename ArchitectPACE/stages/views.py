
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import get_object_or_404, render, redirect
from django.contrib import messages
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.core.paginator import Paginator
from accounts.permissions import permission_required, get_user_permissions
from accounts.views import is_staff_user
from assignments.models import ProjectAssignment
from projects.models import Project
from stages.models import ProjectStage, ProgressUpdate
from activity.utils import log_activity


@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_stages')
def stages_projects_dashboard(request):

    is_admin = request.user.roles.filter(
        name='Admin'
    ).exists()

    # Completed projects are excluded for everyone.
    active_projects = Project.objects.exclude(
        status='completed'
    )

    if is_admin:
        projects = active_projects

    else:
        assigned_project_ids = ProjectAssignment.objects.filter(
            user=request.user,
            is_active=True
        ).values_list(
            'project_id',
            flat=True
        ).distinct()

        projects = active_projects.filter(
            id__in=assigned_project_ids
        )

    # Order projects before pagination.
    projects = projects.order_by('-updated_at', '-id')

    # Display 10 projects per page.
    paginator = Paginator(projects, 10)

    projects = paginator.get_page(
        request.GET.get('page')
    )

    context = {
        'projects': projects,
        'active_nav': 'stages',
        'dashboard_title': 'Project Stages',
        'permissions': get_user_permissions(request.user),
    }

    return render(
        request,
        'stages/projects_dashboard.html',
        context
    )


@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_stages')
def create_stage(request, project_id):

    # Prevent access to completed projects.
    project = get_object_or_404(
        Project.objects.exclude(status='completed'),
        id=project_id
    )

    is_admin = request.user.roles.filter(
        name='Admin'
    ).exists()

    # Allow non-admin staff only for their active project assignment.
    if not is_admin:
        has_assignment = ProjectAssignment.objects.filter(
            project=project,
            user=request.user,
            is_active=True
        ).exists()

        if not has_assignment:
            return render(
                request,
                'accounts/access_denied.html',
                status=403
            )

    # Only users assigned to this project can be selected.
    eligible_assignments = ProjectAssignment.objects.filter(
        project=project,
        is_active=True
    ).select_related('user')

    eligible_users = [
        assignment.user
        for assignment in eligible_assignments
    ]

    if request.method == 'POST':

        name = request.POST.get('name', '').strip()
        description = request.POST.get('description', '').strip()
        start_date_value = request.POST.get('start_date', '').strip()
        end_date_value = request.POST.get('end_date', '').strip()
        order_value = request.POST.get('order', '1').strip()
        assigned_user_ids = request.POST.getlist('assigned_users')
        client_visible = request.POST.get('client_visible') == 'on'

        errors = []

        if not name:
            errors.append('Stage name is required.')

        start_date = (
            parse_date(start_date_value)
            if start_date_value else None
        )

        end_date = (
            parse_date(end_date_value)
            if end_date_value else None
        )

        if start_date_value and not start_date:
            errors.append('Enter a valid start date.')

        if end_date_value and not end_date:
            errors.append('Enter a valid end date.')

        if start_date and end_date and end_date < start_date:
            errors.append('End date cannot be before start date.')

        try:
            order = int(order_value)

            if order < 1:
                raise ValueError

        except (TypeError, ValueError):
            order = 1
            errors.append('Stage order must be a positive number.')

        valid_user_ids = {
            str(user.id) for user in eligible_users
        }

        if any(
            user_id not in valid_user_ids
            for user_id in assigned_user_ids
        ):
            errors.append(
                'Select only staff assigned to this project.'
            )

        if errors:

            for error in errors:
                messages.error(request, error)

        else:

            stage = ProjectStage.objects.create(
                project=project,
                name=name,
                description=description,
                start_date=start_date,
                end_date=end_date,
                order=order,
                progress=0,
                status='not_started',
                client_visible=client_visible,
            )

            stage.assigned_users.set([
                user for user in eligible_users
                if str(user.id) in assigned_user_ids
            ])

            messages.success(
                request,
                f'Stage "{stage.name}" created successfully.'
            )

            return redirect(
                'stages:stages_dashboard',
                project_id=project.id
            )

    selected_user_ids = request.POST.getlist('assigned_users')

    context = {
        'project': project,
        'eligible_users': eligible_users,
        'selected_user_ids': selected_user_ids,
        'active_nav': 'stages',
        'dashboard_title': 'Add Project Stage',
        'permissions': get_user_permissions(request.user),
    }

    return render(
        request,
        'stages/create_stage.html',
        context
    )


@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_stages')
def stages_dashboard(request, project_id):

    # Prevent direct access to completed projects.
    project = get_object_or_404(
        Project.objects.exclude(status='completed'),
        id=project_id
    )

    is_admin = request.user.roles.filter(
        name='Admin'
    ).exists()

    assignment = None

    if not is_admin:

        assignment = ProjectAssignment.objects.filter(
            project=project,
            user=request.user,
            is_active=True
        ).first()

        if not assignment:

            return render(
                request,
                'accounts/access_denied.html',
                status=403
            )

    stages = project.stages.all().prefetch_related(
        'assigned_users'
    )

    progress_history = ProgressUpdate.objects.filter(
        stage__project=project
    ).select_related(
        'stage',
        'updated_by'
    ).order_by(
        '-update_date',
        '-created_at'
    )

    is_project_manager = ProjectAssignment.objects.filter(
        project=project,
        user=request.user,
        is_active=True,
        role__name='Project Manager'
    ).exists()

    for stage in stages:

        stage.can_update_progress = (
            is_admin
            or is_project_manager
            or stage.assigned_users.filter(
                pk=request.user.pk
            ).exists()
        )

    permissions = get_user_permissions(request.user)

    notifications = request.user.notifications.all().order_by(
        '-created_at'
    )[:5]

    unread_notification_count = request.user.notifications.filter(
        is_read=False
    ).count()

    context = {
        'project': project,
        'assignment': assignment,
        'stages': stages,
        'permissions': permissions,
        'active_nav': 'stages',
        'dashboard_title': 'Project Stages',
        'notifications': notifications,
        'unread_notification_count': unread_notification_count,
        'progress_history': progress_history,
    }

    return render(
        request,
        'stages/dashboard.html',
        context
    )


@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_stages')
def update_stage_progress(request, project_id, stage_id):

    if request.method != 'POST':

        return redirect(
            'stages:stages_dashboard',
            project_id=project_id
        )

    # Completed projects cannot receive progress updates.
    project = get_object_or_404(
        Project.objects.exclude(status='completed'),
        id=project_id
    )

    stage = get_object_or_404(
        ProjectStage,
        id=stage_id,
        project=project
    )

    is_admin = request.user.roles.filter(
        name='Admin'
    ).exists()

    # Admin can update progress for any stage in an active project.
    # Check active project assignment.
    active_assignment = ProjectAssignment.objects.filter(
        project=project,
        user=request.user,
        is_active=True
    )

    is_project_manager = active_assignment.filter(
        role__name='Project Manager'
    ).exists()

    # Other authorized staff roles.
    allowed_roles = [
        'Architect',
        'Civil Engineer',
        'Site Manager',
        'Site Engineer',
    ]

    has_allowed_role = active_assignment.filter(
        role__name__in=allowed_roles
    ).exists()

    is_assigned_to_stage = stage.assigned_users.filter(
        pk=request.user.pk
    ).exists()

    # Admin and Project Manager can update all stages.
    # Other staff can update only their assigned stages.
    if not is_admin:

        if is_project_manager:
            pass

        elif not has_allowed_role or not is_assigned_to_stage:

            return render(
                request,
                'accounts/access_denied.html',
                status=403
            )
    # Validate progress percentage.
    try:

        progress = int(request.POST.get('progress', ''))

    except (TypeError, ValueError):

        messages.error(
            request,
            'Enter a valid progress percentage.'
        )

        return redirect(
            'stages:stages_dashboard',
            project_id=project.id
        )

    if not 0 <= progress <= 100:

        messages.error(
            request,
            'Progress must be between 0 and 100.'
        )

        return redirect(
            'stages:stages_dashboard',
            project_id=project.id
        )

    # Save remarks and progress history.
    remarks = request.POST.get('remarks', '').strip()

    ProgressUpdate.objects.create(
        stage=stage,
        progress=progress,
        remarks=remarks,
        updated_by=request.user,
        update_date=timezone.localdate()
    )

    # Record stage progress activity.
    log_activity(
        user=request.user,
        action='update',
        description=(
            f'Updated {stage.name} progress to {progress}% '
            f'in project {project.name}'
        ),
        project=project,
        request=request
    )

    messages.success(
        request,
        f'{stage.name} progress updated to {progress}%.'
    )

    return redirect(
        'stages:stages_dashboard',
        project_id=project.id
    )
