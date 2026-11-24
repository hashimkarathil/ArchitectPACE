import os
from django.db.models import Q
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from accounts.permissions import get_user_permissions
from accounts.views import is_staff_user, STAFF_ROLES
from assignments.models import ProjectAssignment
from projects.models import Project
from django.core.paginator import Paginator
from .models import Message, MessageRead, ProjectChatAccess


# --------------------------------------------------
# CHAT ACCESS HELPERS
# --------------------------------------------------

def is_chat_admin(user):
    return (
        user.is_authenticated
        and user.roles.filter(name='Admin').exists()
    )


def is_project_manager(user, project):

    if project.status == 'completed':
        return False

    return ProjectAssignment.objects.filter(
        project=project,
        user=user,
        role__name='Project Manager',
        is_active=True
    ).exists()


def has_project_chat_access(user, project):

    if not user.is_authenticated:
        return False

    # Completed projects cannot be accessed through Communication.
    if project.status == 'completed':
        return False

    if is_chat_admin(user):
        return True

    if is_project_manager(user, project):
        return True

    return ProjectChatAccess.objects.filter(
        project=project,
        user=user,
        is_active=True
    ).exists()


def get_accessible_chat_projects(user):

    # Completed projects are hidden from everyone, including Admin.
    active_projects = Project.objects.exclude(
        status='completed'
    )

    if is_chat_admin(user):
        return active_projects

    # Projects where the user is an active Project Manager.
    pm_project_ids = ProjectAssignment.objects.filter(
        user=user,
        role__name='Project Manager',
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

    # Projects where chat access has been granted.
    chat_project_ids = ProjectChatAccess.objects.filter(
        user=user,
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

    return active_projects.filter(
        Q(id__in=pm_project_ids) |
        Q(id__in=chat_project_ids)
    ).distinct()


# --------------------------------------------------
# COMMUNICATION DASHBOARD
# --------------------------------------------------
# --------------------------------------------------
# COMMUNICATION DASHBOARD
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
def communication_dashboard(request):

    projects = get_accessible_chat_projects(
        request.user
    )

    # Order projects consistently.
    projects = projects.order_by(
        '-updated_at',
        '-id'
    )

    # Pagination: 10 projects per page.
    paginator = Paginator(projects, 10)

    projects = paginator.get_page(
        request.GET.get('page')
    )

    context = {
        'projects': projects,
        'active_nav': 'communication',
        'dashboard_title': 'Communication',
        'permissions': get_user_permissions(request.user),
    }

    return render(
        request,
        'communication/projects_dashboard.html',
        context
    )

# --------------------------------------------------
# PROJECT CHAT
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
def project_messages(request, project_id):

    # Only accessible, non-completed projects are available.
    projects = get_accessible_chat_projects(
        request.user
    )

    project = get_object_or_404(
        projects,
        id=project_id
    )

    if not has_project_chat_access(
        request.user,
        project
    ):
        return render(
            request,
            'accounts/access_denied.html',
            status=403
        )

    admin_access = is_chat_admin(
        request.user
    )

    assignment = ProjectAssignment.objects.filter(
        project=project,
        user=request.user,
        role__name='Project Manager',
        is_active=True
    ).select_related(
        'role'
    ).first()

    # --------------------------------------------------
    # SEND MESSAGE
    # --------------------------------------------------

    if request.method == 'POST':

        message_text = request.POST.get(
            'message',
            ''
        ).strip()

        attachment = request.FILES.get(
            'attachment'
        )

        if attachment:

            allowed_extensions = {
                '.pdf',
                '.jpg',
                '.jpeg',
                '.png',
                '.doc',
                '.docx',
                '.xls',
                '.xlsx',
            }

            file_extension = os.path.splitext(
                attachment.name
            )[1].lower()

            if file_extension not in allowed_extensions:

                messages.error(
                    request,
                    'Unsupported file type. Upload PDF, image, Word, '
                    'or Excel files only.'
                )

                return redirect(
                    'communication:project_messages',
                    project_id=project.id
                )

            max_file_size = 10 * 1024 * 1024

            if attachment.size > max_file_size:

                messages.error(
                    request,
                    'Attachment size cannot exceed 10 MB.'
                )

                return redirect(
                    'communication:project_messages',
                    project_id=project.id
                )

        if not message_text and not attachment:

            messages.error(
                request,
                'Please enter a message or attach a file.'
            )

            return redirect(
                'communication:project_messages',
                project_id=project.id
            )

        if len(message_text) > 2000:

            messages.error(
                request,
                'Messages cannot exceed 2000 characters.'
            )

            return redirect(
                'communication:project_messages',
                project_id=project.id
            )

        Message.objects.create(
            project=project,
            sender=request.user,
            message=message_text,
            attachment=attachment
        )

        return redirect(
            'communication:project_messages',
            project_id=project.id
        )

    # --------------------------------------------------
    # DISPLAY MESSAGES
    # --------------------------------------------------

    project_messages = Message.objects.filter(
        project=project,
        is_active=True
    ).select_related(
        'sender'
    ).order_by(
        'sent_at'
    )

    # Mark unread messages as read.
    MessageRead.objects.filter(
        message__project=project,
        user=request.user,
        is_read=False
    ).update(
        is_read=True,
        read_at=timezone.now()
    )

    chat_accesses = ProjectChatAccess.objects.filter(
        project=project,
        is_active=True
    ).select_related(
        'user',
        'granted_by'
    )

    context = {
        'projects': projects,
        'project': project,
        'assignment': assignment,
        'project_messages': project_messages,
        'chat_accesses': chat_accesses,
        'is_chat_admin': admin_access,
        'active_nav': 'communication',
        'dashboard_title': 'Communication',
        'permissions': get_user_permissions(request.user),
    }

    return render(
        request,
        'communication/project_messages.html',
        context
    )


# --------------------------------------------------
# ADMIN - CLEAR PROJECT CHAT
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@require_POST
def clear_project_chat(request, project_id):

    if not is_chat_admin(request.user):

        return render(
            request,
            'accounts/access_denied.html',
            status=403
        )

    # Completed projects cannot be modified.
    project = get_object_or_404(
        Project.objects.exclude(
            status='completed'
        ),
        id=project_id
    )

    cleared_count = Message.objects.filter(
        project=project,
        is_active=True
    ).update(
        is_active=False
    )

    messages.success(
        request,
        f'Chat cleared successfully. {cleared_count} messages were hidden.'
    )

    return redirect(
        'communication:project_messages',
        project_id=project.id
    )


# --------------------------------------------------
# ADMIN - MANAGE PROJECT CHAT MEMBERS
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
def manage_chat_access(request, project_id):

    if not is_chat_admin(request.user):

        return render(
            request,
            'accounts/access_denied.html',
            status=403
        )

    # Completed projects cannot have chat members managed.
    project = get_object_or_404(
        Project.objects.exclude(
            status='completed'
        ),
        id=project_id
    )

    User = get_user_model()

    # All active staff except Admin accounts.
    available_staff = User.objects.filter(
        is_active=True,
        roles__name__in=STAFF_ROLES
    ).exclude(
        roles__name='Admin'
    ).distinct().order_by(
        'username'
    )

    if request.method == 'POST':

        selected_ids = request.POST.getlist(
            'staff_ids'
        )

        selected_staff = available_staff.filter(
            id__in=selected_ids
        )

        added_count = 0
        restored_count = 0

        for staff in selected_staff:

            access, created = ProjectChatAccess.objects.get_or_create(
                project=project,
                user=staff,
                defaults={
                    'granted_by': request.user,
                    'is_active': True,
                }
            )

            if created:

                added_count += 1

            elif not access.is_active:

                access.is_active = True
                access.granted_by = request.user
                access.granted_at = timezone.now()

                access.save(
                    update_fields=[
                        'is_active',
                        'granted_by',
                        'granted_at',
                    ]
                )

                restored_count += 1

        if added_count or restored_count:

            messages.success(
                request,
                f'{added_count} staff added and '
                f'{restored_count} previous access entries restored.'
            )

        else:

            messages.info(
                request,
                'No new staff members were selected.'
            )

        return redirect(
            'communication:manage_chat_access',
            project_id=project.id
        )

    chat_accesses = ProjectChatAccess.objects.filter(
        project=project,
        is_active=True
    ).select_related(
        'user',
        'granted_by'
    ).order_by(
        'user__username'
    )

    context = {
        'project': project,
        'available_staff': available_staff,
        'chat_accesses': chat_accesses,
        'active_nav': 'communication',
        'dashboard_title': 'Manage Chat Members',
        'permissions': get_user_permissions(request.user),
    }

    return render(
        request,
        'communication/manage_chat_access.html',
        context
    )


# --------------------------------------------------
# ADMIN - REMOVE PROJECT CHAT MEMBER
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@require_POST
def remove_chat_access(request, project_id, user_id):

    if not is_chat_admin(request.user):

        return render(
            request,
            'accounts/access_denied.html',
            status=403
        )

    # Completed projects cannot have chat membership modified.
    project = get_object_or_404(
        Project.objects.exclude(
            status='completed'
        ),
        id=project_id
    )

    User = get_user_model()

    target_user = get_object_or_404(
        User,
        id=user_id
    )

    if target_user.roles.filter(name='Admin').exists():

        messages.error(
            request,
            'Admin access cannot be revoked through chat membership.'
        )

    else:

        access = get_object_or_404(
            ProjectChatAccess,
            project=project,
            user=target_user
        )

        if not access.is_active:

            messages.info(
                request,
                'This staff member already has inactive chat access.'
            )

        else:

            access.is_active = False

            access.save(
                update_fields=['is_active']
            )

            messages.success(
                request,
                f'Chat access removed for {target_user.username}.'
            )

    return redirect(
        'communication:manage_chat_access',
        project_id=project.id
    )
