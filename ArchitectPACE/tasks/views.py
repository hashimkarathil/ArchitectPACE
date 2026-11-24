
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.core.paginator import Paginator
from activity.utils import log_activity
from accounts.permissions import get_user_permissions, permission_required
from accounts.views import is_staff_user
from assignments.models import ProjectAssignment
from projects.models import Project

from .models import Task, TaskProgressUpdate


User = get_user_model()


# --------------------------------------------------
# PROJECT ACCESS HELPER
# --------------------------------------------------

def get_project_assignment(request, project_id):

    # Completed projects are not accessible through Tasks.
    project = get_object_or_404(
        Project.objects.exclude(status='completed'),
        id=project_id
    )

    is_admin = request.user.roles.filter(
        name='Admin'
    ).exists()

    if is_admin:
        return project, None

    assignment = ProjectAssignment.objects.filter(
        project=project,
        user=request.user,
        is_active=True
    ).first()

    if not assignment:
        return None, None

    return project, assignment


# --------------------------------------------------
# TASKS DASHBOARD
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_tasks')
def tasks_dashboard(request, project_id):

    project, assignment = get_project_assignment(
        request,
        project_id
    )

    if project is None:
        return render(
            request,
            'accounts/access_denied.html',
            status=403
        )

    tasks = project.tasks.all()

    return render(
        request,
        'tasks/dashboard.html',
        {
            'project': project,
            'assignment': assignment,
            'tasks': tasks,
        }
    )


# --------------------------------------------------
# CREATE TASK
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_tasks')
def create_task(request, project_id):

    project, assignment = get_project_assignment(
        request,
        project_id
    )

    if project is None:
        return render(
            request,
            'accounts/access_denied.html',
            status=403
        )

    stages = project.stages.all()

    project_staff = User.objects.filter(
        project_assignments__project=project,
        project_assignments__is_active=True,
        is_active=True
    ).distinct()

    if request.method == 'POST':

        title = request.POST.get(
            'title', ''
        ).strip()

        if not title:
            return render(
                request,
                'tasks/create_task.html',
                {
                    'project': project,
                    'assignment': assignment,
                    'stages': stages,
                    'project_staff': project_staff,
                    'priority_choices': Task.PRIORITY_CHOICES,
                    'status_choices': Task.STATUS_CHOICES,
                    'error': 'Task title is required.'
                },
                status=400
            )

        description = request.POST.get(
            'description', ''
        ).strip()

        stage_id = request.POST.get('stage')

        assigned_to_id = request.POST.get(
            'assigned_to'
        )

        priority = request.POST.get(
            'priority', 'medium'
        ).strip()

        status = request.POST.get(
            'status', 'todo'
        ).strip()

        valid_priorities = [
            choice[0] for choice in Task.PRIORITY_CHOICES
        ]

        valid_statuses = [
            choice[0] for choice in Task.STATUS_CHOICES
        ]

        if priority not in valid_priorities:
            error = 'Please select a valid task priority.'

        elif status not in valid_statuses:
            error = 'Please select a valid task status.'

        else:
            error = None

        if error:
            return render(
                request,
                'tasks/create_task.html',
                {
                    'project': project,
                    'assignment': assignment,
                    'stages': stages,
                    'project_staff': project_staff,
                    'priority_choices': Task.PRIORITY_CHOICES,
                    'status_choices': Task.STATUS_CHOICES,
                    'error': error,
                },
                status=400
            )

        # Validate progress.
        try:
            progress = int(
                request.POST.get('progress') or 0
            )

        except (ValueError, TypeError):
            return render(
                request,
                'tasks/create_task.html',
                {
                    'project': project,
                    'assignment': assignment,
                    'stages': stages,
                    'project_staff': project_staff,
                    'priority_choices': Task.PRIORITY_CHOICES,
                    'status_choices': Task.STATUS_CHOICES,
                    'error': 'Please enter a valid progress value.'
                },
                status=400
            )

        if not 0 <= progress <= 100:
            return render(
                request,
                'tasks/create_task.html',
                {
                    'project': project,
                    'assignment': assignment,
                    'stages': stages,
                    'project_staff': project_staff,
                    'priority_choices': Task.PRIORITY_CHOICES,
                    'status_choices': Task.STATUS_CHOICES,
                    'error': 'Progress must be between 0 and 100.'
                },
                status=400
            )

        # Validate dates.
        raw_start_date = request.POST.get(
            'start_date', ''
        ).strip()

        raw_due_date = request.POST.get(
            'due_date', ''
        ).strip()

        start_date = (
            parse_date(raw_start_date)
            if raw_start_date else None
        )

        due_date = (
            parse_date(raw_due_date)
            if raw_due_date else None
        )

        date_error = None

        if raw_start_date and start_date is None:
            date_error = 'Please enter a valid start date.'

        elif raw_due_date and due_date is None:
            date_error = 'Please enter a valid due date.'

        elif start_date and due_date and start_date > due_date:
            date_error = 'Start date cannot be later than due date.'

        if date_error:
            return render(
                request,
                'tasks/create_task.html',
                {
                    'project': project,
                    'assignment': assignment,
                    'stages': stages,
                    'project_staff': project_staff,
                    'priority_choices': Task.PRIORITY_CHOICES,
                    'status_choices': Task.STATUS_CHOICES,
                    'error': date_error,
                },
                status=400
            )

        # Validate project stage.
        stage = None

        if stage_id:
            stage = get_object_or_404(
                project.stages,
                pk=stage_id
            )

        # Validate assigned staff member.
        assigned_to = None

        if assigned_to_id:
            assigned_to = get_object_or_404(
                project_staff,
                pk=assigned_to_id
            )

        # Create task.
        task = Task.objects.create(
            project=project,
            stage=stage,
            title=title,
            description=description,
            assigned_to=assigned_to,
            priority=priority,
            status=status,
            progress=progress,
            start_date=start_date,
            due_date=due_date
        )

        log_activity(
            user=request.user,
            action='create',
            description=(
                f'Created task: {task.title} '
                f'in project {project.name}'
            ),
            project=project,
            request=request
        )

        return redirect(
            'task_detail',
            project_id=project.id,
            task_id=task.id
        )

    return render(
        request,
        'tasks/create_task.html',
        {
            'project': project,
            'assignment': assignment,
            'stages': stages,
            'project_staff': project_staff,
            'priority_choices': Task.PRIORITY_CHOICES,
            'status_choices': Task.STATUS_CHOICES,
        }
    )


# --------------------------------------------------
# TASK DETAIL
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_tasks')
def task_detail(request, project_id, task_id):

    project, assignment = get_project_assignment(
        request,
        project_id
    )

    if project is None:
        return render(
            request,
            'accounts/access_denied.html',
            status=403
        )

    task = get_object_or_404(
        Task,
        id=task_id,
        project=project
    )

    return render(
        request,
        'tasks/task_detail.html',
        {
            'project': project,
            'assignment': assignment,
            'task': task,
        }
    )


# --------------------------------------------------
# EDIT TASK
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_tasks')
def edit_task(request, project_id, task_id):

    project, assignment = get_project_assignment(
        request,
        project_id
    )

    if project is None:
        return render(
            request,
            'accounts/access_denied.html',
            status=403
        )

    task = get_object_or_404(
        Task,
        id=task_id,
        project=project
    )

    stages = project.stages.all()

    project_staff = User.objects.filter(
        project_assignments__project=project,
        project_assignments__is_active=True,
        is_active=True
    ).distinct()

    if request.method == 'POST':

        title = request.POST.get(
            'title', ''
        ).strip()

        if not title:
            return render(
                request,
                'tasks/edit_task.html',
                {
                    'project': project,
                    'assignment': assignment,
                    'task': task,
                    'stages': stages,
                    'project_staff': project_staff,
                    'priority_choices': Task.PRIORITY_CHOICES,
                    'status_choices': Task.STATUS_CHOICES,
                    'error': 'Task title is required.'
                },
                status=400
            )

        description = request.POST.get(
            'description', ''
        ).strip()

        stage_id = request.POST.get('stage')

        assigned_to_id = request.POST.get(
            'assigned_to'
        )

        priority = request.POST.get(
            'priority', 'medium'
        ).strip()

        status = request.POST.get(
            'status', 'todo'
        ).strip()

        valid_priorities = [
            choice[0] for choice in Task.PRIORITY_CHOICES
        ]

        valid_statuses = [
            choice[0] for choice in Task.STATUS_CHOICES
        ]

        if priority not in valid_priorities:
            error = 'Please select a valid task priority.'

        elif status not in valid_statuses:
            error = 'Please select a valid task status.'

        else:
            error = None

        if error:
            return render(
                request,
                'tasks/edit_task.html',
                {
                    'project': project,
                    'assignment': assignment,
                    'task': task,
                    'stages': stages,
                    'project_staff': project_staff,
                    'priority_choices': Task.PRIORITY_CHOICES,
                    'status_choices': Task.STATUS_CHOICES,
                    'error': error,
                },
                status=400
            )

        try:
            progress = int(
                request.POST.get('progress') or 0
            )

        except (ValueError, TypeError):
            return render(
                request,
                'tasks/edit_task.html',
                {
                    'project': project,
                    'assignment': assignment,
                    'task': task,
                    'stages': stages,
                    'project_staff': project_staff,
                    'priority_choices': Task.PRIORITY_CHOICES,
                    'status_choices': Task.STATUS_CHOICES,
                    'error': 'Please enter a valid progress value.'
                },
                status=400
            )

        if not 0 <= progress <= 100:
            return render(
                request,
                'tasks/edit_task.html',
                {
                    'project': project,
                    'assignment': assignment,
                    'task': task,
                    'stages': stages,
                    'project_staff': project_staff,
                    'priority_choices': Task.PRIORITY_CHOICES,
                    'status_choices': Task.STATUS_CHOICES,
                    'error': 'Progress must be between 0 and 100.'
                },
                status=400
            )

        raw_start_date = request.POST.get(
            'start_date', ''
        ).strip()

        raw_due_date = request.POST.get(
            'due_date', ''
        ).strip()

        start_date = (
            parse_date(raw_start_date)
            if raw_start_date else None
        )

        due_date = (
            parse_date(raw_due_date)
            if raw_due_date else None
        )

        date_error = None

        if raw_start_date and start_date is None:
            date_error = 'Please enter a valid start date.'

        elif raw_due_date and due_date is None:
            date_error = 'Please enter a valid due date.'

        elif start_date and due_date and start_date > due_date:
            date_error = 'Start date cannot be later than due date.'

        if date_error:
            return render(
                request,
                'tasks/edit_task.html',
                {
                    'project': project,
                    'assignment': assignment,
                    'task': task,
                    'stages': stages,
                    'project_staff': project_staff,
                    'priority_choices': Task.PRIORITY_CHOICES,
                    'status_choices': Task.STATUS_CHOICES,
                    'error': date_error,
                },
                status=400
            )

        stage = None

        if stage_id:
            stage = get_object_or_404(
                project.stages,
                pk=stage_id
            )

        assigned_to = None

        if assigned_to_id:
            assigned_to = get_object_or_404(
                project_staff,
                pk=assigned_to_id
            )

        task.title = title
        task.description = description
        task.stage = stage
        task.assigned_to = assigned_to
        task.priority = priority
        task.status = status
        task.progress = progress
        task.start_date = start_date
        task.due_date = due_date

        task.save()

        log_activity(
            user=request.user,
            action='update',
            description=(
                f'Updated task: {task.title} '
                f'in project {project.name}'
            ),
            project=project,
            request=request
        )

        return redirect(
            'task_detail',
            project_id=project.id,
            task_id=task.id
        )

    return render(
        request,
        'tasks/edit_task.html',
        {
            'project': project,
            'assignment': assignment,
            'task': task,
            'stages': stages,
            'project_staff': project_staff,
            'priority_choices': Task.PRIORITY_CHOICES,
            'status_choices': Task.STATUS_CHOICES,
        }
    )


# --------------------------------------------------
# DELETE TASK
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_tasks')
def delete_task(request, project_id, task_id):

    project, assignment = get_project_assignment(
        request,
        project_id
    )

    if project is None:
        return render(
            request,
            'accounts/access_denied.html',
            status=403
        )

    task = get_object_or_404(
        Task,
        id=task_id,
        project=project
    )

    if request.method == 'POST':

        task.delete()

        return redirect(
            'tasks_dashboard',
            project_id=project.id
        )

    return render(
        request,
        'tasks/delete_task.html',
        {
            'project': project,
            'assignment': assignment,
            'task': task,
        }
    )


# --------------------------------------------------
# UPDATE TASK PROGRESS
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_tasks')
def update_task_progress(request, project_id, task_id):

    project, assignment = get_project_assignment(
        request,
        project_id
    )

    if project is None:
        return render(
            request,
            'accounts/access_denied.html',
            status=403
        )

    task = get_object_or_404(
        Task,
        id=task_id,
        project=project
    )

    if request.method == 'POST':

        try:
            progress = int(
                request.POST.get('progress', 0)
            )

        except (ValueError, TypeError):
            return render(
                request,
                'tasks/update_progress.html',
                {
                    'project': project,
                    'assignment': assignment,
                    'task': task,
                    'error': 'Please enter a valid progress value.'
                },
                status=400
            )

        if not 0 <= progress <= 100:
            return render(
                request,
                'tasks/update_progress.html',
                {
                    'project': project,
                    'assignment': assignment,
                    'task': task,
                    'error': 'Progress must be between 0 and 100.'
                },
                status=400
            )

        remarks = request.POST.get(
            'remarks', ''
        ).strip()

        raw_update_date = request.POST.get(
            'update_date', ''
        ).strip()

        if not raw_update_date:
            update_date = timezone.localdate()

        else:
            update_date = parse_date(
                raw_update_date
            )

            if update_date is None:
                return render(
                    request,
                    'tasks/update_progress.html',
                    {
                        'project': project,
                        'assignment': assignment,
                        'task': task,
                        'error': 'Please enter a valid progress update date.'
                    },
                    status=400
                )

        TaskProgressUpdate.objects.create(
            task=task,
            progress=progress,
            remarks=remarks,
            updated_by=request.user,
            update_date=update_date
        )

        log_activity(
            user=request.user,
            action='update',
            description=(
                f'Updated progress for task: {task.title} '
                f'in project {project.name}'
            ),
            project=project,
            request=request
        )

        return redirect(
            'task_detail',
            project_id=project.id,
            task_id=task.id
        )

    return render(
        request,
        'tasks/update_progress.html',
        {
            'project': project,
            'assignment': assignment,
            'task': task,
        }
    )


# --------------------------------------------------
# TASKS PROJECTS DASHBOARD
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_tasks')
def tasks_projects_dashboard(request):

    # Completed projects are excluded for everyone.
    active_projects = Project.objects.exclude(
        status='completed'
    )

    if request.user.roles.filter(
        name='Admin'
    ).exists():

        projects = active_projects

    else:

        assigned_project_ids = ProjectAssignment.objects.filter(
            user=request.user,
            is_active=True,
            project__status__in=[
                'planning',
                'ongoing',
                'on_hold',
                'cancelled',
            ]
        ).values_list(
            'project_id',
            flat=True
        ).distinct()

        projects = active_projects.filter(
            id__in=assigned_project_ids
        )

    # Order projects
    projects = projects.select_related(
        'client'
    ).order_by(
        '-updated_at'
    )

    # Pagination - 10 projects per page
    paginator = Paginator(
        projects,
        10
    )

    projects = paginator.get_page(
        request.GET.get('page')
    )

    context = {
        'projects': projects,
        'active_nav': 'tasks',
        'dashboard_title': 'Tasks',
        'permissions': get_user_permissions(request.user),
    }

    return render(
        request,
        'tasks/projects_dashboard.html',
        context
    )
