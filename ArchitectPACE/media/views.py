
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from activity.utils import log_activity
from accounts.permissions import get_user_permissions, permission_required
from accounts.views import is_staff_user
from assignments.models import ProjectAssignment
from projects.models import Project

from .forms import MediaForm
from .models import Media


def is_admin_user(user):
    return user.roles.filter(name='Admin').exists()


def has_project_access(user, project):
    # Completed projects must not be accessible,
    # including for Admin users.
    if project.status == 'completed':
        return False

    if is_admin_user(user):
        return True

    return ProjectAssignment.objects.filter(
        project=project,
        user=user,
        is_active=True
    ).exists()


def can_access_media(user, media_item):
    if is_admin_user(user):
        return True

    user_role_ids = user.roles.values_list('id', flat=True)

    # New media: user must have one of the allowed roles.
    if media_item.allowed_roles.exists():
        return media_item.allowed_roles.filter(
            id__in=user_role_ids
        ).exists()

    # Legacy media without assigned roles:
    # only its uploader can access it.
    return media_item.uploaded_by_id == user.id


def assign_allowed_roles(media_item, user, selected_roles):
    """
    Save selected roles and automatically include
    all roles assigned to the uploader.
    """
    selected_role_ids = set(
        selected_roles.values_list('id', flat=True)
    )

    uploader_role_ids = set(
        user.roles.values_list('id', flat=True)
    )

    media_item.allowed_roles.set(
        selected_role_ids | uploader_role_ids
    )


@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_media')
def media_projects_dashboard(request):

    # Completed projects are excluded for everyone.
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
        ).distinct()

        projects = active_projects.filter(
            id__in=assigned_project_ids
        )

    # Order projects before pagination.
    projects = projects.order_by(
        '-updated_at',
        '-id'
    )

    # Display 10 projects per page.
    paginator = Paginator(projects, 10)

    projects = paginator.get_page(
        request.GET.get('page')
    )

    context = {
        'projects': projects,
        'active_nav': 'media',
        'dashboard_title': 'Project Media',
        'permissions': get_user_permissions(request.user),
    }

    return render(
        request,
        'media/projects_dashboard.html',
        context
    )



@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_media')
def media_dashboard(request, project_id):

    # Block direct access to completed projects.
    project = get_object_or_404(
        Project.objects.exclude(status='completed'),
        id=project_id
    )

    is_admin = is_admin_user(request.user)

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

    # Only show media assigned to the user's roles.
    media_items = project.media.all()

    if not is_admin:
        user_role_ids = request.user.roles.values_list(
            'id',
            flat=True
        )

        media_items = media_items.filter(
            Q(allowed_roles__in=user_role_ids)
            | Q(
                allowed_roles__isnull=True,
                uploaded_by=request.user
            )
        ).distinct()

    media_items = media_items.select_related(
        'stage',
        'task',
        'daily_report',
        'uploaded_by'
    ).order_by('-created_at')

    photo_count = media_items.filter(
        media_type='photo'
    ).count()

    video_count = media_items.filter(
        media_type='video'
    ).count()

    design_count = media_items.filter(
        media_type__in=['3d_image', '3d_model']
    ).count()

    client_visible_count = media_items.filter(
        client_visible=True
    ).count()

    return render(
        request,
        'media/dashboard.html',
        {
            'project': project,
            'assignment': assignment,
            'media_items': media_items,
            'photo_count': photo_count,
            'video_count': video_count,
            'design_count': design_count,
            'client_visible_count': client_visible_count,
            'is_admin': is_admin,
        }
    )


@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_media')
def upload_project_media(request, project_id):

    # Block uploads to completed projects.
    project = get_object_or_404(
        Project.objects.exclude(status='completed'),
        id=project_id
    )

    is_admin = is_admin_user(request.user)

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

    if request.method == 'POST':
        form = MediaForm(
            request.POST,
            request.FILES,
            project=project
        )

        if form.is_valid():
            with transaction.atomic():

                media_item = form.save(commit=False)
                media_item.project = project
                media_item.uploaded_by = request.user
                media_item.save()

                selected_roles = form.cleaned_data.get(
                    'allowed_roles'
                )

                if selected_roles is None:
                    selected_roles = request.user.roles.all()

                assign_allowed_roles(
                    media_item,
                    request.user,
                    selected_roles
                )

                log_activity(
                    user=request.user,
                    action='create',
                    description=(
                        f'Uploaded {media_item.media_type}: '
                        f'{media_item.title} in project {project.name}'
                    ),
                    project=project,
                    request=request
                )

            messages.success(
                request,
                'Media uploaded successfully.'
            )

            return redirect(
                'media:media_dashboard',
                project_id=project.id
            )

    else:
        form = MediaForm(project=project)

    return render(
        request,
        'media/upload.html',
        {
            'project': project,
            'form': form,
            'is_admin': is_admin,
            'assignment': assignment,
        }
    )


@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_media')
def update_media(request, project_id, media_id):

    # Block editing media belonging to completed projects.
    project = get_object_or_404(
        Project.objects.exclude(status='completed'),
        id=project_id
    )

    media_item = get_object_or_404(
        Media,
        id=media_id,
        project=project
    )

    if not has_project_access(request.user, project):
        return render(
            request,
            'accounts/access_denied.html',
            status=403
        )

    if not can_access_media(request.user, media_item):
        return render(
            request,
            'accounts/access_denied.html',
            status=403
        )

    if request.method == 'POST':
        form = MediaForm(
            request.POST,
            request.FILES,
            instance=media_item,
            project=project
        )

        if form.is_valid():

            old_file_name = media_item.file.name
            old_file_storage = media_item.file.storage

            with transaction.atomic():

                updated_media = form.save(commit=False)
                updated_media.save()

                selected_roles = form.cleaned_data.get(
                    'allowed_roles'
                )

                if selected_roles is None:
                    selected_roles = request.user.roles.all()

                assign_allowed_roles(
                    updated_media,
                    request.user,
                    selected_roles
                )

                new_file_name = updated_media.file.name

                if old_file_name != new_file_name:
                    transaction.on_commit(
                        lambda storage=old_file_storage,
                        name=old_file_name: storage.delete(name)
                    )

                log_activity(
                    user=request.user,
                    action='update',
                    description=(
                        f'Updated media: {updated_media.title} '
                        f'in project {project.name}'
                    ),
                    project=project,
                    request=request
                )

            messages.success(
                request,
                'Media updated successfully.'
            )

            return redirect(
                'media:media_dashboard',
                project_id=project.id
            )

    else:
        form = MediaForm(
            instance=media_item,
            project=project
        )

    return render(
        request,
        'media/upload.html',
        {
            'project': project,
            'form': form,
            'media_item': media_item,
            'is_edit': True,
            'is_admin': is_admin_user(request.user),
        }
    )


@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_media')
@require_POST
def delete_media(request, project_id, media_id):

    # Block deletion of media belonging to completed projects.
    project = get_object_or_404(
        Project.objects.exclude(status='completed'),
        id=project_id
    )

    media_item = get_object_or_404(
        Media,
        id=media_id,
        project=project
    )

    if not has_project_access(request.user, project):
        return render(
            request,
            'accounts/access_denied.html',
            status=403
        )

    if not can_access_media(request.user, media_item):
        return render(
            request,
            'accounts/access_denied.html',
            status=403
        )

    file_name = media_item.file.name
    file_storage = media_item.file.storage
    media_title = media_item.title

    with transaction.atomic():

        media_item.delete()

        transaction.on_commit(
            lambda storage=file_storage,
            name=file_name: storage.delete(name)
        )

        log_activity(
            user=request.user,
            action='delete',
            description=(
                f'Deleted media: {media_title} '
                f'from project {project.name}'
            ),
            project=project,
            request=request
        )

    messages.success(
        request,
        'Media deleted successfully.'
    )

    return redirect(
        'media:media_dashboard',
        project_id=project.id
    )
