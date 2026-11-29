
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import get_object_or_404, redirect, render

from communication.models import ProjectChatAccess
from accounts.permissions import permission_required, get_user_permissions
from identity.models import User, Role
from projects.models import Project
from .models import ProjectAssignment


ACTIVE_PROJECT_STATUSES = [
    'planning',
    'ongoing',
    'on_hold',
    'cancelled',
]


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


def is_admin_user(user):
    return user.is_authenticated and user.roles.filter(
        name='Admin'
    ).exists()


def get_manageable_projects(user):
    """
    Admin: all non-completed projects.
    Other staff: only projects where they have an active assignment.
    """

    projects = Project.objects.exclude(
        status='completed'
    )

    if is_admin_user(user):
        return projects

    assigned_project_ids = ProjectAssignment.objects.filter(
        user=user,
        is_active=True,
        project__status__in=ACTIVE_PROJECT_STATUSES,
    ).values_list(
        'project_id',
        flat=True
    )

    return projects.filter(
        id__in=assigned_project_ids
    )


def get_active_project_or_404(project_id, user):
    return get_object_or_404(
        get_manageable_projects(user),
        id=project_id
    )


def get_active_assignment_or_404(assignment_id, user):
    """
    Only allow managing assignments inside accessible projects.
    """

    return get_object_or_404(
        ProjectAssignment.objects.select_related(
            'project',
            'user',
            'role'
        ).filter(
            project__in=get_manageable_projects(user),
            project__status__in=ACTIVE_PROJECT_STATUSES,
        ),
        id=assignment_id
    )


def revoke_chat_access_if_no_active_assignment(project_id, user_id):
    has_active_assignment = ProjectAssignment.objects.filter(
        project_id=project_id,
        user_id=user_id,
        is_active=True,
    ).exists()

    if not has_active_assignment:
        ProjectChatAccess.objects.filter(
            project_id=project_id,
            user_id=user_id,
            is_active=True,
        ).update(is_active=False)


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
        project__in=get_manageable_projects(request.user),
        project__status__in=ACTIVE_PROJECT_STATUSES,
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

    project = get_active_project_or_404(
        project_id,
        request.user
    )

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
            'permissions': get_user_permissions(request.user),
            'active_nav': 'assignments',
            'dashboard_title': 'Project Team',
        }
    )


@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_assignments')
def assignment_create(request, project_id=None):

    projects = get_manageable_projects(
        request.user
    ).order_by('name')

    selected_project = None

    if project_id:
        selected_project = get_object_or_404(
            projects,
            id=project_id
        )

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

        # Project must belong to the current user's accessible projects.
        project = get_object_or_404(
            projects,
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
            'permissions': get_user_permissions(request.user),
            'active_nav': 'assignments',
            'dashboard_title': 'Assign Staff',
        }
    )


@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_assignments')
def assignment_edit(request, assignment_id):

    assignment = get_active_assignment_or_404(
        assignment_id,
        request.user
    )

    projects = get_manageable_projects(
        request.user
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

        old_project_id = assignment.project_id
        old_user_id = assignment.user_id

        project_id = request.POST.get('project')
        user_id = request.POST.get('user')
        role_id = request.POST.get('role')

        notes = request.POST.get(
            'notes',
            ''
        ).strip()

        is_active = request.POST.get('is_active') == 'on'

        # Prevent moving an assignment to an inaccessible project.
        assignment.project = get_object_or_404(
            projects,
            id=project_id
        )

        assignment.user = get_object_or_404(
            User,
            id=user_id,
            is_active=True
        )

        assignment.role = get_object_or_404(
            roles,
            id=role_id
        )

        assignment.notes = notes
        assignment.is_active = is_active

        assignment.save()

        revoke_chat_access_if_no_active_assignment(
            old_project_id,
            old_user_id
        )

        messages.success(
            request,
            'Project assignment updated successfully.'
        )

        return redirect(
            'project_assignment_list',
            project_id=assignment.project_id
        )

    return render(
        request,
        'assignments/assignment_form.html',
        {
            'assignment': assignment,
            'projects': projects,
            'users': users,
            'roles': roles,
            'selected_project': assignment.project,
            'permissions': get_user_permissions(request.user),
            'active_nav': 'assignments',
            'dashboard_title': 'Edit Assignment',
        }
)


@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_assignments')
def assignment_delete(request, assignment_id):

    assignment = get_active_assignment_or_404(
        assignment_id,
        request.user
    )

    if request.method == 'POST':

        old_project_id = assignment.project_id
        old_user_id = assignment.user_id

        assignment.delete()

        revoke_chat_access_if_no_active_assignment(
            old_project_id,
            old_user_id
        )

        messages.success(
            request,
            'Project assignment deleted successfully.'
        )

        return redirect(
            'project_assignment_list',
            project_id=old_project_id
        )

    return render(
        request,
        'assignments/assignment_confirm_delete.html',
        {
            'assignment': assignment
        }
    )
