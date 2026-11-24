from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.shortcuts import render, get_object_or_404, redirect

from accounts.permissions import (
    get_user_permissions,
    permission_required,
)
from accounts.views import is_staff_user

from assignments.models import ProjectAssignment
from projects.models import Project
from documents.models import Document
from media.models import Media

from .models import (
    ProjectOverview,
    BuildingDetails,
    RoadDetails,
    BridgeDetails,
    RenovationDetails,
    LandscapingDetails,
)

from .forms import (
    ProjectOverviewForm,
    DETAIL_FORMS,
)

from activity.utils import log_activity


# --------------------------------------------------
# PROJECT ACCESS
# --------------------------------------------------

def is_admin_user(user):
    return user.roles.filter(name='Admin').exists()


def check_project_access(user, project_id):

    project = get_object_or_404(
        Project.objects.exclude(status='completed'),
        id=project_id
    )

    if is_admin_user(user):
        return project

    assigned = ProjectAssignment.objects.filter(
        user=user,
        project=project,
        is_active=True
    ).exists()

    if not assigned:
        raise PermissionDenied

    return project


# --------------------------------------------------
# DETAIL FORM HELPERS
# --------------------------------------------------

DETAIL_MODELS = [
    BuildingDetails,
    RoadDetails,
    BridgeDetails,
    RenovationDetails,
    LandscapingDetails,
]


def get_detail_instance(overview, form_class):

    if not form_class:
        return None

    model = form_class._meta.model

    return model.objects.filter(
        overview=overview
    ).first()


def remove_other_detail_records(overview, selected_model):

    for model in DETAIL_MODELS:

        if model != selected_model:
            model.objects.filter(
                overview=overview
            ).delete()


# --------------------------------------------------
# PROJECT OVERVIEW PROJECTS DASHBOARD
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('view_project_overview')
def project_overview_projects_dashboard(request):

    active_projects = Project.objects.exclude(
        status='completed'
    )

    if is_admin_user(request.user):

        projects = active_projects

    else:

        assigned_project_ids = ProjectAssignment.objects.filter(
            user=request.user,
            is_active=True
        ).values_list(
            'project_id',
            flat=True
        )

        projects = active_projects.filter(
            id__in=assigned_project_ids
        )

    projects = projects.order_by(
        '-updated_at',
        '-id'
    ).distinct()

    paginator = Paginator(projects, 10)

    projects = paginator.get_page(
        request.GET.get('page')
    )

    context = {
        'projects': projects,
        'active_nav': 'project_overview',
        'dashboard_title': 'Project Structure Overview',
        'permissions': get_user_permissions(request.user),
    }

    return render(
        request,
        'project_overview/projects_dashboard.html',
        context
    )


# --------------------------------------------------
# PROJECT OVERVIEW DETAIL
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('view_project_overview')
def project_overview_detail(request, project_id):

    # Check project access
    project = check_project_access(
        request.user,
        project_id
    )

    permissions = get_user_permissions(request.user)

    # Check whether overview exists
    overview = ProjectOverview.objects.filter(
        project=project
    ).first()

    # Handle projects without an overview
    if not overview:

        if 'manage_project_overview' in permissions:

            return redirect(
                'project_overview:project_overview_create',
                project_id=project.id
            )

        context = {
            'project': project,
            'active_nav': 'project_overview',
            'dashboard_title': 'Structure Overview',
            'permissions': permissions,
            'is_admin': is_admin_user(request.user),
        }

        return render(
            request,
            'project_overview/overview_not_configured.html',
            context
        )

    # Get subtype-specific details
    detail_form_class = DETAIL_FORMS.get(
        overview.project_type
    )

    detail = get_detail_instance(
        overview,
        detail_form_class
    )

    # 2D DRAWINGS - DOCUMENTS
    drawings = Document.objects.filter(
        project=project,
        document_type__in=[
            'drawing',
            'floor_plan',
            'elevation',
        ]
    ).select_related(
        'stage',
        'task',
        'uploaded_by'
    ).order_by('-created_at')

    # 2D DRAWINGS - PROJECT MEDIA
    drawings_2d = Media.objects.filter(
        project=project,
        media_type='2d_drawing'
    )

    # SITE PROGRESS MEDIA
    site_media = Media.objects.filter(
        project=project,
        media_type__in=[
            'photo',
            'video',
            '3d_image',
        ]
    )

    # MEDIA ROLE PERMISSIONS
    if not is_admin_user(request.user):

        user_role_ids = request.user.roles.values_list(
            'id',
            flat=True
        )

        media_permission_filter = (
            Q(allowed_roles__in=user_role_ids)
            |
            Q(
                allowed_roles__isnull=True,
                uploaded_by=request.user
            )
        )

        drawings_2d = drawings_2d.filter(
            media_permission_filter
        ).distinct()

        site_media = site_media.filter(
            media_permission_filter
        ).distinct()

    drawings_2d = drawings_2d.select_related(
        'stage',
        'task',
        'daily_report',
        'uploaded_by'
    ).prefetch_related(
        'allowed_roles'
    ).order_by('-created_at')

    site_media = site_media.select_related(
        'stage',
        'task',
        'daily_report',
        'uploaded_by'
    ).prefetch_related(
        'allowed_roles'
    ).order_by('-created_at')

    # 3D MODELS
    models_3d = Media.objects.filter(
        project=project,
        media_type='3d_model'
    )

    if not is_admin_user(request.user):

        models_3d = models_3d.filter(
            media_permission_filter
        ).distinct()

    models_3d = models_3d.select_related(
        'stage',
        'task',
        'daily_report',
        'uploaded_by'
    ).prefetch_related(
        'allowed_roles'
    ).order_by('-created_at')

    # CONTEXT
    context = {
        'project': project,
        'overview': overview,
        'detail': detail,

        'drawings': drawings,
        'drawings_2d': drawings_2d,
        'models_3d': models_3d,
        'site_media': site_media,

        'active_nav': 'project_overview',
        'dashboard_title': 'Structure Overview',

        'permissions': permissions,
        'is_admin': is_admin_user(request.user),
    }

    return render(
        request,
        'project_overview/overview_detail.html',
        context
    )

# --------------------------------------------------
# CREATE PROJECT OVERVIEW
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_project_overview')
def project_overview_create(request, project_id):

    project = check_project_access(
        request.user,
        project_id
    )

    existing_overview = ProjectOverview.objects.filter(
        project=project
    ).first()

    if existing_overview:

        messages.info(
            request,
            'A Structure Overview already exists for this project.'
        )

        return redirect(
            'project_overview:project_overview_detail',
            project_id=project.id
        )

    if request.method == 'POST':

        overview_form = ProjectOverviewForm(request.POST)

        overview_valid = overview_form.is_valid()

        project_type = (
            overview_form.cleaned_data.get('project_type')
            if overview_valid
            else request.POST.get('project_type', 'building')
        )

        detail_form_class = DETAIL_FORMS.get(
            project_type
        )

        detail_form = (
            detail_form_class(request.POST)
            if detail_form_class
            else None
        )

        detail_valid = (
            detail_form.is_valid()
            if detail_form
            else True
        )

        if overview_valid and detail_valid:

            try:

                with transaction.atomic():

                    overview = overview_form.save(
                        commit=False
                    )

                    overview.project = project
                    overview.save()

                    if detail_form:

                        detail = detail_form.save(
                            commit=False
                        )

                        detail.overview = overview
                        detail.save()

                    log_activity(
                        user=request.user,
                        action='create',
                        description=(
                            f'Created {project_type} Structure Overview '
                            f'for project {project.name}'
                        ),
                        project=project,
                        request=request
                    )

                messages.success(
                    request,
                    'Project Structure Overview created successfully.'
                )

                return redirect(
                    'project_overview:project_overview_detail',
                    project_id=project.id
                )

            except Exception:

                messages.error(
                    request,
                    'Unable to create the Project Structure Overview.'
                )

    else:

        overview_form = ProjectOverviewForm()

        project_type = 'building'

        detail_form_class = DETAIL_FORMS.get(
            project_type
        )

        detail_form = (
            detail_form_class()
            if detail_form_class
            else None
        )

    context = {
        'project': project,
        'overview_form': overview_form,
        'detail_form': detail_form,

        'active_nav': 'project_overview',
        'dashboard_title': 'Create Structure Overview',

        'permissions': get_user_permissions(
            request.user
        ),

        'is_edit': False,
    }

    return render(
        request,
        'project_overview/overview_form.html',
        context
    )


# --------------------------------------------------
# UPDATE PROJECT OVERVIEW
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_project_overview')
def project_overview_update(request, project_id):

    project = check_project_access(
        request.user,
        project_id
    )

    overview = get_object_or_404(
        ProjectOverview,
        project=project
    )

    if request.method == 'POST':

        overview_form = ProjectOverviewForm(
            request.POST,
            instance=overview
        )

        overview_valid = overview_form.is_valid()

        project_type = (
            overview_form.cleaned_data.get('project_type')
            if overview_valid
            else request.POST.get(
                'project_type',
                overview.project_type
            )
        )

        detail_form_class = DETAIL_FORMS.get(
            project_type
        )

        detail_instance = get_detail_instance(
            overview,
            detail_form_class
        )

        detail_form = (
            detail_form_class(
                request.POST,
                instance=detail_instance
            )
            if detail_form_class
            else None
        )

        detail_valid = (
            detail_form.is_valid()
            if detail_form
            else True
        )

        if overview_valid and detail_valid:

            try:

                changed_fields = overview_form.changed_data.copy()

                if detail_form:

                    changed_fields.extend(
                        detail_form.changed_data
                    )

                with transaction.atomic():

                    updated_overview = overview_form.save()

                    selected_model = (
                        detail_form_class._meta.model
                        if detail_form_class
                        else None
                    )

                    remove_other_detail_records(
                        updated_overview,
                        selected_model
                    )

                    if detail_form:

                        detail = detail_form.save(
                            commit=False
                        )

                        detail.overview = updated_overview
                        detail.save()

                    log_activity(
                        user=request.user,
                        action='update',
                        description=(
                            f'Updated Structure Overview for '
                            f'project {project.name}. '
                            f'Changed fields: '
                            f'{", ".join(changed_fields) if changed_fields else "None"}'
                        ),
                        project=project,
                        request=request
                    )

                messages.success(
                    request,
                    'Project Structure Overview updated successfully.'
                )

                return redirect(
                    'project_overview:project_overview_detail',
                    project_id=project.id
                )

            except Exception:

                messages.error(
                    request,
                    'Unable to update the Project Structure Overview.'
                )

    else:

        overview_form = ProjectOverviewForm(
            instance=overview
        )

        project_type = overview.project_type

        detail_form_class = DETAIL_FORMS.get(
            project_type
        )

        detail_instance = get_detail_instance(
            overview,
            detail_form_class
        )

        detail_form = (
            detail_form_class(
                instance=detail_instance
            )
            if detail_form_class
            else None
        )

    context = {
        'project': project,
        'overview': overview,

        'overview_form': overview_form,
        'detail_form': detail_form,

        'active_nav': 'project_overview',
        'dashboard_title': 'Edit Structure Overview',

        'permissions': get_user_permissions(
            request.user
        ),

        'is_edit': True,
    }

    return render(
        request,
        'project_overview/overview_form.html',
        context
    )