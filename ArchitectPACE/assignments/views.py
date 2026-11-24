
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import get_object_or_404, redirect, render

from accounts.permissions import (
    permission_required,
    get_user_permissions,
)
from identity.models import User, Role
from projects.models import Project
from .models import ProjectAssignment


def is_staff_user(user):
    if not user.is_authenticated:
        return False

    staff_roles = [
        'Admin',
        'Architect',
        'Civil Engineer',
        'Project Manager',
        'Site Manager',
        'Site Engineer',
        'Accountant',
        'Employee',
    ]

    return user.roles.filter(name__in=staff_roles).exists()


def get_active_project_or_404(project_id):
    """
    Completed projects cannot be managed through active assignments.
    """
    return get_object_or_404(
        Project.objects.exclude(status='completed'),
        id=project_id
    )


def get_active_assignment_or_404(assignment_id):
    """
    Prevent editing or deleting assignments belonging to
    completed projects.
    """
    return get_object_or_404(
        ProjectAssignment.objects.select_related('project'),
        id=assignment_id,
        project__status__in=[
            'planning',
            'ongoing',
            'on_hold',
            'cancelled',
        ]
    )


@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_assignments')
def assignment_list(request):

    assignments = ProjectAssignment.objects.select_related(
        'project',
        'user',
        'role'
    ).filter(
        is_active=True,
        project__status__in=[
            'planning',
            'ongoing',
            'on_hold',
            'cancelled',
        ]
    ).order_by(
        'project__name',
        'user__username'
    )

    context = {
        'assignments': assignments,
        'permissions': get_user_permissions(request.user),
        'active_nav': 'assignments',
        'dashboard_title': 'Team & Assignments',
    }

    return render(
        request,
        'assignments/assignment_list.html',
        context
    )


@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_assignments')
def project_assignment_list(request, project_id):

    project = get_active_project_or_404(project_id)

    assignments = ProjectAssignment.objects.select_related(
        'project',
        'user',
        'role'
    ).filter(
        project=project,
        is_active=True
    ).order_by(
        'user__username'
    )

    return render(
        request,
        'assignments/project_assignment_list.html',
        {
            'project': project,
            'assignments': assignments,
        }
    )


@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_assignments')
def assignment_create(request, project_id=None):

    selected_project = None

    if project_id:
        selected_project = get_active_project_or_404(project_id)

    projects = Project.objects.exclude(
        status='completed'
    ).order_by('name')

    users = User.objects.filter(
        is_active=True
    ).exclude(
        roles__name='Client'
    ).distinct().order_by(
        'username'
    )

    roles = Role.objects.exclude(
        name='Client'
    ).order_by('name')

    if request.method == 'POST':

        selected_project_id = request.POST.get('project')
        user_id = request.POST.get('user')
        role_id = request.POST.get('role')

        notes = request.POST.get(
            'notes',
            ''
        ).strip()

        project = get_object_or_404(
            Project.objects.exclude(status='completed'),
            id=selected_project_id
        )

        user = get_object_or_404(
            User,
            id=user_id,
            is_active=True
        )

        role = get_object_or_404(
            Role.objects.exclude(name='Client'),
            id=role_id
        )

        already_assigned = ProjectAssignment.objects.filter(
            project=project,
            user=user,
            role=role,
            is_active=True
        ).exists()

        if already_assigned:

            messages.error(
                request,
                'This user is already assigned to this project with this role.'
            )

        else:

            ProjectAssignment.objects.create(
                project=project,
                user=user,
                role=role,
                notes=notes,
                is_active=True
            )

            messages.success(
                request,
                'Project assignment created successfully.'
            )

            return redirect(
                'project_assignment_list',
                project_id=project.id
            )

    return render(
        request,
        'assignments/assignment_form.html',
        {
            'assignment': None,
            'projects': projects,
            'users': users,
            'roles': roles,
            'selected_project': selected_project,
        }
    )


@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_assignments')
def assignment_edit(request, assignment_id):

    assignment = get_active_assignment_or_404(assignment_id)

    projects = Project.objects.exclude(
        status='completed'
    ).order_by('name')

    users = User.objects.filter(
        is_active=True
    ).exclude(
        roles__name='Client'
    ).distinct().order_by('username')

    roles = Role.objects.exclude(
        name='Client'
    ).order_by('name')

    if request.method == 'POST':

        project_id = request.POST.get('project')
        user_id = request.POST.get('user')
        role_id = request.POST.get('role')

        notes = request.POST.get(
            'notes',
            ''
        ).strip()

        is_active = request.POST.get('is_active') == 'on'

        assignment.project = get_object_or_404(
            Project.objects.exclude(status='completed'),
            id=project_id
        )

        assignment.user = get_object_or_404(
            User,
            id=user_id,
            is_active=True
        )

        assignment.role = get_object_or_404(
            Role.objects.exclude(name='Client'),
            id=role_id
        )

        assignment.notes = notes
        assignment.is_active = is_active

        assignment.save()

        messages.success(
            request,
            'Project assignment updated successfully.'
        )

        return redirect('assignment_list')

    return render(
        request,
        'assignments/assignment_form.html',
        {
            'assignment': assignment,
            'projects': projects,
            'users': users,
            'roles': roles,
        }
    )


@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_assignments')
def assignment_delete(request, assignment_id):

    assignment = get_active_assignment_or_404(assignment_id)

    if request.method == 'POST':

        assignment.delete()

        messages.success(
            request,
            'Project assignment deleted successfully.'
        )

        return redirect('assignment_list')

    return render(
        request,
        'assignments/assignment_confirm_delete.html',
        {
            'assignment': assignment
        }
    )
