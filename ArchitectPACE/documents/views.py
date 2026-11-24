
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST
from django.core.paginator import Paginator
from accounts.permissions import get_user_permissions, permission_required
from accounts.views import is_staff_user
from assignments.models import ProjectAssignment
from projects.models import Project
from activity.utils import log_activity
from .forms import DocumentForm


# ==========================================================
# DOCUMENT PROJECTS DASHBOARD
# ==========================================================

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_documents')
def documents_projects_dashboard(request):

    is_admin = request.user.roles.filter(
        name='Admin'
    ).exists()

    # Exclude completed projects for everyone.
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
        'active_nav': 'documents',
        'dashboard_title': 'Documents',
        'permissions': get_user_permissions(request.user),
    }

    return render(
        request,
        'documents/projects_dashboard.html',
        context
    )


# ==========================================================
# PROJECT DOCUMENTS DASHBOARD
# ==========================================================

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_documents')
def documents_dashboard(request, project_id):

    # Block completed projects, including direct URL access.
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

    # Get all project documents.
    documents_list = project.documents.all().order_by('-created_at')

    # Pagination: 10 documents per page.
    paginator = Paginator(documents_list, 10)

    page_obj = paginator.get_page(request.GET.get('page'))

    documents = page_obj

    context = {
        'project': project,
        'assignment': assignment,
        'documents': documents,
        'page_obj': page_obj,
        'is_admin': is_admin,
        'permissions': get_user_permissions(request.user),
    }

    return render(
        request,
        'documents/dashboard.html',
        context
    )


# ==========================================================
# UPLOAD DOCUMENT
# ==========================================================

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_documents')
@require_http_methods(["GET", "POST"])
def upload_document(request, project_id):

    # Completed projects cannot receive new documents.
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

    if request.method == 'POST':

        form = DocumentForm(
            request.POST,
            request.FILES,
            project=project
        )

        if form.is_valid():

            document = form.save(commit=False)

            document.project = project
            document.uploaded_by = request.user

            document.save()

            # Activity History.
            log_activity(
                user=request.user,
                action='create',
                description=(
                    f'Uploaded document: {document.title} '
                    f'in project {project.name}'
                ),
                project=project,
                request=request
            )

            messages.success(
                request,
                'Document uploaded successfully.'
            )

            return redirect(
                'documents:documents_dashboard',
                project_id=project.id
            )

    else:

        form = DocumentForm(
            project=project
        )

    context = {
        'project': project,
        'assignment': assignment,
        'form': form,
        'is_admin': is_admin,
        'permissions': get_user_permissions(request.user),
    }

    return render(
        request,
        'documents/upload.html',
        context
    )


# ==========================================================
# UPDATE DOCUMENT
# ==========================================================

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_documents')
@require_http_methods(["GET", "POST"])
def update_document(request, project_id, document_id):

    # Block completed projects.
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

    document = get_object_or_404(
        project.documents,
        id=document_id
    )

    if request.method == 'POST':

        old_file = document.file

        form = DocumentForm(
            request.POST,
            request.FILES,
            instance=document,
            project=project
        )

        if form.is_valid():

            changed_fields = form.changed_data.copy()

            with transaction.atomic():

                updated_document = form.save()

                # Remove old file only after database commit.
                if (
                    old_file
                    and old_file.name
                    and old_file.name != updated_document.file.name
                ):
                    transaction.on_commit(
                        lambda: old_file.delete(save=False)
                    )

                # Activity History.
                log_activity(
                    user=request.user,
                    action='update',
                    description=(
                        f'Updated document: {updated_document.title} '
                        f'in project {project.name}. '
                        f'Changed fields: {", ".join(changed_fields)}'
                    ),
                    project=project,
                    request=request
                )

            messages.success(
                request,
                'Document updated successfully.'
            )

            return redirect(
                'documents:documents_dashboard',
                project_id=project.id
            )

    else:

        form = DocumentForm(
            instance=document,
            project=project
        )

    context = {
        'project': project,
        'assignment': assignment,
        'form': form,
        'document': document,
        'is_edit': True,
        'is_admin': is_admin,
        'permissions': get_user_permissions(request.user),
    }

    return render(
        request,
        'documents/upload.html',
        context
    )


# ==========================================================
# DELETE DOCUMENT
# ADMIN ONLY
# ==========================================================

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_documents')
@require_POST
def delete_document(request, project_id, document_id):

    # Even Admin cannot delete documents through active
    # module URLs after the project is completed.
    project = get_object_or_404(
        Project.objects.exclude(status='completed'),
        id=project_id
    )

    is_admin = request.user.roles.filter(
        name='Admin'
    ).exists()

    # Only Admin can delete documents.
    if not is_admin:
        return render(
            request,
            'accounts/access_denied.html',
            status=403
        )

    document = get_object_or_404(
        project.documents,
        id=document_id
    )

    document_title = document.title
    stored_file = document.file

    with transaction.atomic():

        document.delete()

        # Delete physical file after database commit.
        if stored_file and stored_file.name:

            transaction.on_commit(
                lambda: stored_file.delete(save=False)
            )

        # Activity History.
        log_activity(
            user=request.user,
            action='delete',
            description=(
                f'Deleted document: {document_title} '
                f'from project {project.name}'
            ),
            project=project,
            request=request
        )

    messages.success(
        request,
        'Document deleted successfully.'
    )

    return redirect(
        'documents:documents_dashboard',
        project_id=project.id
    )
