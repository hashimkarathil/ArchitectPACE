
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import render, get_object_or_404, redirect

from accounts.permissions import get_user_permissions, permission_required
from accounts.views import is_staff_user
from assignments.models import ProjectAssignment
from projects.models import Project
from django.core.paginator import Paginator
from .models import Issue
from .forms import IssueForm
from activity.utils import log_activity


def is_admin_user(user):
    return user.roles.filter(name='Admin').exists()


# --------------------------------------------------
# ISSUES PROJECTS DASHBOARD
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_issues')
def issues_projects_dashboard(request):

    # Completed projects must not appear in the Issues dashboard.
    active_projects = Project.objects.exclude(
        status='completed'
    )

    if is_admin_user(request.user):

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
        )

        projects = active_projects.filter(
            id__in=assigned_project_ids
        )

    # Order projects consistently.
    projects = projects.order_by(
        '-updated_at',
        '-id'
    )

    # Pagination: 10 projects per page.
    paginator = Paginator(
        projects,
        10
    )

    projects = paginator.get_page(
        request.GET.get('page')
    )

    context = {
        'projects': projects,
        'active_nav': 'issues',
        'dashboard_title': 'Issues',
        'permissions': get_user_permissions(request.user),
    }

    return render(
        request,
        'issues/projects_dashboard.html',
        context
    )


# --------------------------------------------------
# PROJECT ISSUES DASHBOARD
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_issues')
def issues_dashboard(request, project_id):

    # Block completed projects, including Admin access.
    project = get_object_or_404(
        Project.objects.exclude(status='completed'),
        id=project_id
    )

    is_admin = is_admin_user(request.user)

    if not is_admin:

        assigned = ProjectAssignment.objects.filter(
            user=request.user,
            project=project,
            is_active=True
        ).exists()

        if not assigned:
            raise PermissionDenied

    # Get all issues belonging to this project.
    all_issues = Issue.objects.filter(
        project=project
    ).select_related(
        'stage',
        'reported_by',
        'assigned_to'
    ).order_by('-created_at')

    # Total count before applying filters.
    total_issues = all_issues.count()

    issues = all_issues

    search = request.GET.get('search', '').strip()
    status = request.GET.get('status', '').strip()
    priority = request.GET.get('priority', '').strip()

    if search:
        issues = issues.filter(
            Q(title__icontains=search) |
            Q(description__icontains=search)
        )

    if status:
        issues = issues.filter(
            status=status
        )

    if priority:
        issues = issues.filter(
            priority=priority
        )

    # Pagination.
    issue_paginator = Paginator(
        issues.distinct(),
        10
    )

    page_number = request.GET.get('page')
    issues_page = issue_paginator.get_page(page_number)

    context = {
        'project': project,
        'issues': issues_page,
        'total_issues': total_issues,
        'filtered_issues': issue_paginator.count,
        'search': search,
        'selected_status': status,
        'selected_priority': priority,

        # Required by base_staff.html.
        'active_nav': 'issues',
        'dashboard_title': 'Project Issues',
        'permissions': get_user_permissions(request.user),
    }

    return render(
        request,
        'issues/dashboard.html',
        context
    )


# --------------------------------------------------
# CREATE NEW PROJECT ISSUE
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_issues')
def issue_create(request, project_id):

    # Block issue creation in completed projects.
    project = get_object_or_404(
        Project.objects.exclude(status='completed'),
        id=project_id
    )

    is_admin = is_admin_user(request.user)

    if not is_admin:

        assigned = ProjectAssignment.objects.filter(
            user=request.user,
            project=project,
            is_active=True
        ).exists()

        if not assigned:
            raise PermissionDenied

    if request.method == 'POST':

        form = IssueForm(
            request.POST,
            project=project
        )

        if form.is_valid():

            issue = form.save(commit=False)

            issue.project = project
            issue.reported_by = request.user
            issue.status = 'open'

            issue.save()

            log_activity(
                user=request.user,
                action='create',
                description=(
                    f'Created issue: {issue.title} '
                    f'in project {project.name}'
                ),
                project=project,
                request=request
            )

            messages.success(
                request,
                f'Issue "{issue.title}" created successfully.'
            )

            return redirect(
                'issues:issues_dashboard',
                project_id=project.id
            )

    else:

        form = IssueForm(
            project=project
        )

    context = {
        'form': form,
        'project': project,
        'active_nav': 'issues',
        'dashboard_title': 'Report New Issue',
        'permissions': get_user_permissions(request.user),
    }

    return render(
        request,
        'issues/issue_form.html',
        context
    )


# --------------------------------------------------
# UPDATE EXISTING PROJECT ISSUE
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_issues')
def issue_update(request, project_id, issue_id):

    # Block issue updates in completed projects.
    project = get_object_or_404(
        Project.objects.exclude(status='completed'),
        id=project_id
    )

    is_admin = is_admin_user(request.user)

    if not is_admin:

        assigned = ProjectAssignment.objects.filter(
            user=request.user,
            project=project,
            is_active=True
        ).exists()

        if not assigned:
            raise PermissionDenied

    issue = get_object_or_404(
        Issue,
        id=issue_id,
        project=project
    )

    if request.method == 'POST':

        old_assigned_to_id = issue.assigned_to_id

        form = IssueForm(
            request.POST,
            instance=issue,
            project=project
        )

        if form.is_valid():

            if form.has_changed():

                issue = form.save()

                log_activity(
                    user=request.user,
                    action='update',
                    description=(
                        f'Updated issue: {issue.title} '
                        f'in project {project.name}'
                    ),
                    project=project,
                    request=request
                )

                if old_assigned_to_id != issue.assigned_to_id:

                    assigned_name = (
                        issue.assigned_to.username
                        if issue.assigned_to
                        else 'Unassigned'
                    )

                    log_activity(
                        user=request.user,
                        action='assign',
                        description=(
                            f'Changed issue assignment for '
                            f'{issue.title} to {assigned_name} '
                            f'in project {project.name}'
                        ),
                        project=project,
                        request=request
                    )

            messages.success(
                request,
                f'Issue "{issue.title}" updated successfully.'
            )

            return redirect(
                'issues:issues_dashboard',
                project_id=project.id
            )

    else:

        form = IssueForm(
            instance=issue,
            project=project
        )

    context = {
        'form': form,
        'project': project,
        'issue': issue,
        'active_nav': 'issues',
        'dashboard_title': 'Update Issue',
        'permissions': get_user_permissions(request.user),
    }

    return render(
        request,
        'issues/issue_form.html',
        context
    )
