
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import transaction, models
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_POST

from accounts.permissions import get_user_permissions, permission_required
from accounts.views import is_staff_user, is_admin_user
from assignments.models import ProjectAssignment
from projects.models import Project

from .models import Resource, ResourceTransaction
from .forms import (
    ResourceForm,
    ResourceUpdateForm,
    ResourceTransactionForm,
)

from activity.utils import log_activity


# --------------------------------------------------
# PROJECT ACCESS
# --------------------------------------------------

def check_project_access(user, project_id):

    # Fetch only projects that are not completed.
    project = get_object_or_404(
        Project.objects.exclude(status='completed'),
        id=project_id
    )

    is_admin = user.roles.filter(name='Admin').exists()

    if is_admin:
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
# RESOURCES PROJECTS DASHBOARD
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_resources')
def resources_projects_dashboard(request):

    # Completed projects are excluded for everyone.
    active_projects = Project.objects.exclude(
        status='completed'
    )

    is_admin = request.user.roles.filter(
        name='Admin'
    ).exists()

    if is_admin:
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
        ).values_list('project_id', flat=True)

        projects = active_projects.filter(
            id__in=assigned_project_ids
        )

    # Order projects consistently.
    projects = projects.order_by('-updated_at', '-id')

    # Pagination: 10 projects per page.
    paginator = Paginator(projects, 10)

    projects = paginator.get_page(
        request.GET.get('page')
    )

    context = {
        'projects': projects,
        'active_nav': 'resources',
        'dashboard_title': 'Resources',
        'permissions': get_user_permissions(request.user),
    }

    return render(
        request,
        'resources/projects_dashboard.html',
        context
    )


# --------------------------------------------------
# PROJECT RESOURCES DASHBOARD
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_resources')
def resources_dashboard(request, project_id):

    project = check_project_access(
        request.user,
        project_id
    )

    resources = Resource.objects.filter(
        project=project
    ).order_by('name')

    transaction_list = ResourceTransaction.objects.filter(
        resource__project=project
    ).select_related(
        'resource',
        'created_by'
    ).order_by(
        '-transaction_date',
        '-created_at'
    )

    transaction_paginator = Paginator(
        transaction_list,
        10
    )

    transaction_page_number = request.GET.get('page')

    transactions = transaction_paginator.get_page(
        transaction_page_number
    )

    resources_total_value = sum(
        resource.total_value for resource in resources
    )

    context = {
        'project': project,
        'resources': resources,
        'transactions': transactions,
        'resource_count': resources.count(),
        'low_stock_count': resources.filter(
            quantity__lte=models.F('minimum_stock')
        ).count(),
        'active_nav': 'resources',
        'dashboard_title': 'Project Resources',
        'permissions': get_user_permissions(request.user),
        'resources_total_value': resources_total_value,
        'is_admin': request.user.roles.filter(
            name='Admin'
        ).exists(),
    }

    return render(
        request,
        'resources/dashboard.html',
        context
    )


# --------------------------------------------------
# CREATE RESOURCE
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_resources')
def resource_create(request, project_id):

    project = check_project_access(
        request.user,
        project_id
    )

    if request.method == 'POST':

        form = ResourceForm(request.POST)

        if form.is_valid():

            resource = form.save(commit=False)
            resource.project = project
            resource.save()

            log_activity(
                user=request.user,
                action='create',
                description=(
                    f'Created resource: {resource.name} '
                    f'for project {project.name}'
                ),
                project=project,
                request=request
            )

            messages.success(
                request,
                f'{resource.name} was added successfully.'
            )

            return redirect(
                'resources:resources_dashboard',
                project_id=project.id
            )

    else:
        form = ResourceForm()

    return render(
        request,
        'resources/resource_form.html',
        {
            'form': form,
            'project': project,
            'active_nav': 'resources',
            'dashboard_title': 'Add Resource',
            'permissions': get_user_permissions(request.user),
        }
    )


# --------------------------------------------------
# UPDATE RESOURCE
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_resources')
def resource_update(request, project_id, resource_id):

    project = check_project_access(
        request.user,
        project_id
    )

    resource = get_object_or_404(
        Resource,
        id=resource_id,
        project=project
    )

    if request.method == 'POST':

        form = ResourceUpdateForm(
            request.POST,
            instance=resource
        )

        if form.is_valid():

            old_name = resource.name
            changed_fields = form.changed_data.copy()

            updated_resource = form.save()

            log_activity(
                user=request.user,
                action='update',
                description=(
                    f'Updated resource: {old_name}. '
                    f'Changed fields: {", ".join(changed_fields)}'
                ),
                project=project,
                request=request
            )

            messages.success(
                request,
                f'{updated_resource.name} updated successfully.'
            )

            return redirect(
                'resources:resources_dashboard',
                project_id=project.id
            )

    else:

        form = ResourceUpdateForm(
            instance=resource
        )

    return render(
        request,
        'resources/resource_form.html',
        {
            'form': form,
            'project': project,
            'resource': resource,
            'is_edit': True,
            'active_nav': 'resources',
            'dashboard_title': 'Edit Resource',
            'permissions': get_user_permissions(request.user),
        }
    )


# --------------------------------------------------
# ADMIN - DELETE RESOURCE
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@user_passes_test(is_admin_user, login_url='/staff/')
@permission_required('manage_resources')
@require_POST
def resource_delete(request, project_id, resource_id):

    project = check_project_access(
        request.user,
        project_id
    )

    resource = get_object_or_404(
        Resource,
        id=resource_id,
        project=project
    )

    if resource.transactions.exists():

        messages.error(
            request,
            'This resource cannot be deleted because stock transaction history exists.'
        )

        return redirect(
            'resources:resources_dashboard',
            project_id=project.id
        )

    resource_name = resource.name

    try:
        with transaction.atomic():

            resource.delete()

            log_activity(
                user=request.user,
                action='delete',
                description=f'Deleted resource: {resource_name}',
                project=project,
                request=request
            )

        messages.success(
            request,
            f'{resource_name} deleted successfully.'
        )

    except Exception:
        messages.error(
            request,
            'Unable to delete this resource.'
        )

    return redirect(
        'resources:resources_dashboard',
        project_id=project.id
    )


# --------------------------------------------------
# CREATE STOCK TRANSACTION
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_resources')
def resource_transaction_create(request, project_id, resource_id):

    project = check_project_access(
        request.user,
        project_id
    )

    resource = get_object_or_404(
        Resource,
        id=resource_id,
        project=project
    )

    if request.method == 'POST':

        form = ResourceTransactionForm(request.POST)

        if form.is_valid():

            try:
                with transaction.atomic():

                    stock_transaction = form.save(commit=False)
                    stock_transaction.resource = resource
                    stock_transaction.created_by = request.user
                    stock_transaction.save()

                    log_activity(
                        user=request.user,
                        action='create',
                        description=(
                            f'Recorded {stock_transaction.get_transaction_type_display()} '
                            f'transaction of {stock_transaction.quantity} '
                            f'{resource.unit} for resource {resource.name}'
                        ),
                        project=project,
                        request=request
                    )

                messages.success(
                    request,
                    'Stock transaction recorded successfully.'
                )

                return redirect(
                    'resources:resources_dashboard',
                    project_id=project.id
                )

            except ValidationError as error:
                form.add_error(None, error)

    else:
        form = ResourceTransactionForm()

    return render(
        request,
        'resources/transaction_form.html',
        {
            'form': form,
            'project': project,
            'resource': resource,
            'active_nav': 'resources',
            'dashboard_title': 'Record Stock Transaction',
            'permissions': get_user_permissions(request.user),
        }
    )


# --------------------------------------------------
# ADMIN - EDIT STOCK TRANSACTION
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@user_passes_test(is_admin_user, login_url='/staff/')
@permission_required('manage_resources')
def resource_transaction_edit(request, project_id, transaction_id):

    project = check_project_access(
        request.user,
        project_id
    )

    stock_transaction = get_object_or_404(
        ResourceTransaction,
        id=transaction_id,
        resource__project=project
    )

    if request.method == 'POST':

        form = ResourceTransactionForm(
            request.POST,
            instance=stock_transaction
        )

        if form.is_valid():

            try:
                with transaction.atomic():

                    updated_transaction = form.save(commit=False)
                    updated_transaction.save()

                    log_activity(
                        user=request.user,
                        action='update',
                        description=(
                            f'Updated stock transaction for resource '
                            f'{updated_transaction.resource.name}: '
                            f'{updated_transaction.get_transaction_type_display()} '
                            f'{updated_transaction.quantity} '
                            f'{updated_transaction.resource.unit}'
                        ),
                        project=project,
                        request=request
                    )

                messages.success(
                    request,
                    'Stock transaction updated successfully.'
                )

                return redirect(
                    'resources:resources_dashboard',
                    project_id=project.id
                )

            except ValidationError as error:
                form.add_error(None, error)

    else:
        form = ResourceTransactionForm(
            instance=stock_transaction
        )

    return render(
        request,
        'resources/transaction_form.html',
        {
            'form': form,
            'project': project,
            'resource': stock_transaction.resource,
            'stock_transaction': stock_transaction,
            'is_edit': True,
            'active_nav': 'resources',
            'dashboard_title': 'Edit Stock Transaction',
            'permissions': get_user_permissions(request.user),
        }
    )


# --------------------------------------------------
# ADMIN - DELETE STOCK TRANSACTION
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@user_passes_test(is_admin_user, login_url='/staff/')
@permission_required('manage_resources')
@require_POST
def resource_transaction_delete(request, project_id, transaction_id):

    project = check_project_access(
        request.user,
        project_id
    )

    stock_transaction = get_object_or_404(
        ResourceTransaction,
        id=transaction_id,
        resource__project=project
    )

    try:

        transaction_details = (
            f'{stock_transaction.get_transaction_type_display()} '
            f'{stock_transaction.quantity} '
            f'{stock_transaction.resource.unit} '
            f'for resource {stock_transaction.resource.name}'
        )

        stock_transaction.delete()

        log_activity(
            user=request.user,
            action='delete',
            description=f'Deleted stock transaction: {transaction_details}',
            project=project,
            request=request
        )

        messages.success(
            request,
            'Stock transaction deleted and stock recalculated successfully.'
        )

    except ValidationError as error:

        messages.error(
            request,
            '; '.join(error.messages)
        )

    return redirect(
        'resources:resources_dashboard',
        project_id=project.id
    )
