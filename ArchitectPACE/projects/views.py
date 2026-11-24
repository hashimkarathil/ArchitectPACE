
from django.contrib.auth.decorators import (
    login_required,
    user_passes_test,
)
from django.shortcuts import (
    get_object_or_404,
    redirect,
    render,
)
from django.db.models import Q
from django.core.paginator import Paginator

from accounts.permissions import (
    user_has_permission,
    permission_required,
    get_user_permissions,
)
from clients.models import Client
from assignments.models import ProjectAssignment
from activity.utils import log_activity
from .models import Project


# ==========================================================
# ACCESS HELPERS
# ==========================================================

def can_access_project(user, project):

    if user.roles.filter(
        name='Admin'
    ).exists():

        return True

    return ProjectAssignment.objects.filter(
        project=project,
        user=user,
        is_active=True
    ).exists()


def can_access_project_history(user, project):

    if user.roles.filter(
        name='Admin'
    ).exists():

        return True

    return ProjectAssignment.objects.filter(
        project=project,
        user=user
    ).exists()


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

    return user.roles.filter(
        name__in=staff_roles
    ).exists()


def can_manage_projects(user):

    return user_has_permission(
        user,
        'manage_projects'
    )


# ==========================================================
# PROJECT MANAGEMENT DASHBOARD
# ==========================================================

@login_required(login_url='/staff/')
@user_passes_test(
    is_staff_user,
    login_url='/staff/'
)
def project_management_dashboard(request):

    if not user_has_permission(
        request.user,
        'view_projects'
    ):

        return render(
            request,
            'accounts/access_denied.html',
            status=403
        )

    user = request.user

    if user.roles.filter(
        name='Admin'
    ).exists():

        visible_projects = Project.objects.exclude(
            status='completed'
        )

    else:

        visible_projects = Project.objects.filter(
            assignments__user=user,
            assignments__is_active=True
        ).exclude(
            status='completed'
        ).distinct()

    total_projects = visible_projects.count()

    active_projects = visible_projects.filter(
        status='ongoing'
    ).count()

    context = {
        'total_projects': total_projects,
        'active_projects': active_projects,
        'can_create_project': can_manage_projects(user),
        'active_nav': 'projects',
        'dashboard_title': 'Project Management',
        'permissions': get_user_permissions(user),
    }

    return render(
        request,
        'projects/project_management_dashboard.html',
        context
    )


# ==========================================================
# PROJECT LIST
# ==========================================================

@login_required(login_url='/staff/')
@user_passes_test(
    is_staff_user,
    login_url='/staff/'
)
def project_list(request):

    if not user_has_permission(
        request.user,
        'view_projects'
    ):

        return render(
            request,
            'accounts/access_denied.html',
            status=403
        )

    user = request.user

    if user.roles.filter(
        name='Admin'
    ).exists():

        projects = Project.objects.exclude(
            status='completed'
        )

    else:

        projects = Project.objects.filter(
            assignments__user=user,
            assignments__is_active=True
        ).exclude(
            status='completed'
        ).distinct()

    projects = projects.select_related(
        'client'
    ).order_by(
        '-updated_at'
    )

    # ------------------------------------------------------
    # PAGINATION - 10 PROJECTS PER PAGE
    # ------------------------------------------------------

    paginator = Paginator(
        projects,
        10
    )

    projects = paginator.get_page(
        request.GET.get('page')
    )

    context = {
        'projects': projects,
        'permissions': get_user_permissions(user),
        'active_nav': 'projects',
        'dashboard_title': 'Project Management',
    }

    return render(
        request,
        'projects/project_list.html',
        context
    )


# ==========================================================
# CREATE PROJECT
# ==========================================================

@login_required(login_url='/staff/')
@user_passes_test(
    is_staff_user,
    login_url='/staff/'
)
def project_create(request):

    if not can_manage_projects(request.user):

        return render(
            request,
            'accounts/access_denied.html',
            status=403
        )

    if request.method == 'POST':

        name = request.POST.get('name')
        project_code = request.POST.get('project_code')
        client_id = request.POST.get('client')
        description = request.POST.get('description')
        location = request.POST.get('location')
        start_date = request.POST.get('start_date')

        expected_end_date = request.POST.get(
            'expected_end_date'
        )

        status = request.POST.get(
            'status',
            'planning'
        )

        project = Project.objects.create(
            name=name,
            project_code=project_code,
            client_id=client_id,
            description=description,
            location=location,
            start_date=start_date or None,
            expected_end_date=expected_end_date or None,
            status=status,
        )

        project.save(
            update_fields=['progress']
        )

        log_activity(
            user=request.user,
            action='create',
            description=(
                f'Created project: {project.name} '
                f'({project.project_code})'
            ),
            project=project,
            request=request
        )

        return redirect(
            'project_list'
        )

    clients = Client.objects.filter(
        is_active=True
    ).select_related(
        'user'
    )

    return render(
        request,
        'projects/project_form.html',
        {
            'clients': clients,
        }
    )


# ==========================================================
# EDIT PROJECT
# ==========================================================

@login_required(login_url='/staff/')
@user_passes_test(
    is_staff_user,
    login_url='/staff/'
)
def project_edit(request, project_id):

    if not can_manage_projects(request.user):

        return render(
            request,
            'accounts/access_denied.html',
            status=403
        )

    project = get_object_or_404(
        Project,
        id=project_id
    )

    if request.method == 'POST':

        project.name = request.POST.get('name')

        project.project_code = request.POST.get(
            'project_code'
        )

        project.client_id = request.POST.get(
            'client'
        )

        project.description = request.POST.get(
            'description'
        )

        project.location = request.POST.get(
            'location'
        )

        project.start_date = (
            request.POST.get('start_date')
            or None
        )

        project.expected_end_date = (
            request.POST.get('expected_end_date')
            or None
        )

        project.status = request.POST.get(
            'status'
        )

        project.save()

        log_activity(
            user=request.user,
            action='update',
            description=(
                f'Updated project: {project.name} '
                f'({project.project_code})'
            ),
            project=project,
            request=request
        )

        return redirect(
            'project_list'
        )

    clients = Client.objects.filter(
        is_active=True
    ).select_related(
        'user'
    )

    context = {
        'project': project,
        'clients': clients,
    }

    return render(
        request,
        'projects/project_form.html',
        context
    )


# ==========================================================
# DELETE PROJECT
# ==========================================================

@login_required(login_url='/staff/')
@user_passes_test(
    is_staff_user,
    login_url='/staff/'
)
def project_delete(request, project_id):

    if not can_manage_projects(request.user):

        return render(
            request,
            'accounts/access_denied.html',
            status=403
        )

    project = get_object_or_404(
        Project,
        id=project_id
    )

    if request.method == 'POST':

        project.delete()

        return redirect(
            'project_list'
        )

    return render(
        request,
        'projects/project_confirm_delete.html',
        {
            'project': project,
        }
    )


# ==========================================================
# PROJECT DETAIL
# ==========================================================

@login_required(login_url='/staff/')
@user_passes_test(
    is_staff_user,
    login_url='/staff/'
)
def project_detail(request, project_id):

    if not user_has_permission(
        request.user,
        'view_projects'
    ):

        return render(
            request,
            'accounts/access_denied.html',
            status=403
        )

    project = get_object_or_404(
        Project.objects.select_related(
            'client'
        ),
        id=project_id
    )

    # Completed projects use historical access.
    if project.status == 'completed':

        if not can_access_project_history(
            request.user,
            project
        ):

            return render(
                request,
                'accounts/access_denied.html',
                status=403
            )

    # Other projects require active assignment.
    else:

        if not can_access_project(
            request.user,
            project
        ):

            return render(
                request,
                'accounts/access_denied.html',
                status=403
            )

    assignments = ProjectAssignment.objects.select_related(
        'user',
        'role'
    ).filter(
        project=project,
        is_active=True
    ).order_by(
        'role__name',
        'user__username'
    )

    context = {
        'project': project,
        'assignments': assignments,
        'permissions': get_user_permissions(request.user),
        'active_nav': (
            'project_history'
            if project.status == 'completed'
            else 'projects'
        ),
    }

    return render(
        request,
        'projects/project_detail.html',
        context
    )


# ==========================================================
# PROJECT HISTORY
# ==========================================================

@login_required(login_url='/staff/')
@user_passes_test(
    is_staff_user,
    login_url='/staff/'
)
@permission_required('view_projects')
def project_history(request):

    user = request.user

    is_admin = user.roles.filter(
        name='Admin'
    ).exists()

    # ------------------------------------------------------
    # COMPLETED PROJECTS
    # ------------------------------------------------------

    if is_admin:

        projects = Project.objects.filter(
            status='completed'
        )

    else:

        historical_project_ids = ProjectAssignment.objects.filter(
            user=user,
            project__status='completed'
        ).values_list(
            'project_id',
            flat=True
        ).distinct()

        projects = Project.objects.filter(
            id__in=historical_project_ids,
            status='completed'
        )

    # ------------------------------------------------------
    # SEARCH
    # ------------------------------------------------------

    search_query = request.GET.get(
        'q',
        ''
    ).strip()

    if search_query:

        projects = projects.filter(
            Q(name__icontains=search_query) |
            Q(project_code__icontains=search_query)
        )

    # ------------------------------------------------------
    # ORDERING
    # ------------------------------------------------------

    projects = projects.select_related(
        'client'
    ).order_by(
        '-updated_at'
    )

    # ------------------------------------------------------
    # PAGINATION - 9 PROJECTS PER PAGE
    # ------------------------------------------------------

    paginator = Paginator(
        projects,
        9
    )

    projects = paginator.get_page(
        request.GET.get('page')
    )

    # ------------------------------------------------------
    # CONTEXT
    # ------------------------------------------------------

    context = {
        'projects': projects,
        'search_query': search_query,
        'permissions': get_user_permissions(user),
        'active_nav': 'project_history',
        'dashboard_title': 'Project History',
    }

    return render(
        request,
        'projects/project_history.html',
        context
    )
