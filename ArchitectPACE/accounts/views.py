from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db import transaction, IntegrityError
from django.shortcuts import redirect, render, get_object_or_404
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from projects.models import Project
from .permissions import get_user_permissions, permission_required
from identity.models import User, Role
from notifications.models import Notification
from activity.utils import log_activity
from clients.models import Client
from assignments.models import ProjectAssignment
from clients.models import ( Client,ClientPasswordResetRequest,)
from clients.services import (approve_and_send_password_reset,PasswordResetEmailError,)

# --------------------------------------------------
# STAFF ROLE CHECK
# --------------------------------------------------

STAFF_ROLES = [
    'Admin',
    'Architect',
    'Civil Engineer',
    'Project Manager',
    'Site Manager',
    'Site Engineer',
    'Accountant',
    'Employee',
]


def is_staff_user(user):

    if not user.is_authenticated:
        return False

    return user.roles.filter(
        name__in=STAFF_ROLES
    ).exists()


# --------------------------------------------------
# ADMIN ROLE CHECK
# --------------------------------------------------

def is_admin_user(user):

    if not user.is_authenticated:
        return False

    return user.roles.filter(
        name='Admin'
    ).exists()


# --------------------------------------------------
# DASHBOARD TITLE AND DESCRIPTION
# --------------------------------------------------

ROLE_DASHBOARD_INFO = {
    'Admin': {
        'title': 'Admin Dashboard',
        'description': 'Manage the system, users, projects, and operations.',
    },
    'Architect': {
        'title': 'Architect Dashboard',
        'description': 'Monitor design work, project stages, and documentation.',
    },
    'Civil Engineer': {
        'title': 'Civil Engineer Dashboard',
        'description': 'Monitor engineering tasks and construction progress.',
    },
    'Project Manager': {
        'title': 'Project Manager Dashboard',
        'description': 'Coordinate projects, teams, tasks, and resources.',
    },
    'Site Manager': {
        'title': 'Site Manager Dashboard',
        'description': 'Manage site activities, resources, and daily reports.',
    },
    'Site Engineer': {
        'title': 'Site Engineer Dashboard',
        'description': 'Track site tasks, progress, reports, and issues.',
    },
    'Accountant': {
        'title': 'Accountant Dashboard',
        'description': 'Manage invoices, payments, and financial reports.',
    },
    'Employee': {
        'title': 'Employee Dashboard',
        'description': 'View assigned projects and manage your work.',
    },
}


# --------------------------------------------------
# STAFF LOGIN
# --------------------------------------------------

@ensure_csrf_cookie
def staff_login(request):

    if request.user.is_authenticated:

        # Client-only account
        if (
            request.user.roles.filter(name='Client').exists()
            and not request.user.roles.exclude(name='Client').exists()
        ):
            return redirect('client_dashboard')

        # Staff account
        if request.user.roles.exclude(name='Client').exists():
            return redirect('staff_dashboard')

        messages.error(
            request,
            'No role has been assigned to your account.'
        )

        logout(request)

    if request.method == 'POST':

        username = request.POST.get(
            'username',
            ''
        ).strip()

        password = request.POST.get(
            'password',
            ''
        )

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is None:

            messages.error(
                request,
                'Invalid username or password.'
            )

            return render(
                request,
                'accounts/login.html'
            )

        # A staff account must have at least one non-client role.
        has_staff_role = user.roles.exclude(
            name='Client'
        ).exists()

        if not has_staff_role:

            if user.roles.filter(name='Client').exists():

                messages.error(
                    request,
                    'Client accounts must use the Client Portal.'
                )

            else:

                messages.error(
                    request,
                    'No role has been assigned to your account.'
                )

            return render(
                request,
                'accounts/login.html'
            )

        login(
            request,
            user
        )

        log_activity(
            user=user,
            action='login',
            description='User logged into the staff portal',
            request=request
        )

        return redirect('staff_dashboard')

    return render(
        request,
        'accounts/login.html'
    )


# --------------------------------------------------
# STAFF LOGOUT
# --------------------------------------------------

@login_required(login_url='/staff/')
def staff_logout(request):

    user = request.user

    log_activity(
        user=user,
        action='logout',
        description='User logged out from the staff portal',
        request=request
    )

    logout(request)

    return redirect('staff_login')


# --------------------------------------------------
# STAFF DASHBOARD
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('view_projects')
def staff_dashboard(request):

    user = request.user

    # All assigned roles.
    roles = user.roles.all()

    role_names = list(
        roles.values_list(
            'name',
            flat=True
        )
    )

    # Combined permissions from all roles.
    permissions = get_user_permissions(user)

    # Dashboard title and description.
    if len(role_names) > 1:

        dashboard_title = 'Combined Staff Dashboard'

        dashboard_description = (
            'Your dashboard combines the modules and permissions '
            'available to all your assigned roles.'
        )

    elif role_names and role_names[0] in ROLE_DASHBOARD_INFO:

        role_info = ROLE_DASHBOARD_INFO[role_names[0]]

        dashboard_title = role_info['title']
        dashboard_description = role_info['description']

    else:

        dashboard_title = 'Staff Dashboard'

        dashboard_description = (
            'Manage your assigned projects and permitted modules.'
        )

    # Only active assignments for non-completed projects.
    raw_assignments = user.project_assignments.filter(
        is_active=True
    ).exclude(
        project__status='completed'
    ).select_related(
        'project',
        'role'
    )

    # Group assignments by project to prevent duplicates.
    project_assignment_map = {}

    for assignment in raw_assignments:

        project_id = assignment.project_id

        if project_id not in project_assignment_map:

            assignment.assigned_roles = []

            project_assignment_map[project_id] = assignment

        project_assignment_map[project_id].assigned_roles.append(
            assignment.role.name
        )

    # Unique non-completed project assignments.
    portfolio_assignments = list(
        project_assignment_map.values()
    )

    # Existing dashboard project cards.
    assignments = portfolio_assignments

    # Notifications.
    notifications = Notification.objects.filter(
        recipient=user
    ).order_by(
        '-created_at'
    )

    unread_notification_count = notifications.filter(
        is_read=False
    ).count()

    recent_notifications = notifications[:5]

    context = {
        'user': user,
        'roles': roles,
        'role_names': role_names,

        'assignments': assignments,
        'portfolio_assignments': portfolio_assignments,

        'permissions': permissions,
        'dashboard_title': dashboard_title,
        'dashboard_description': dashboard_description,
        'notifications': recent_notifications,
        'unread_notification_count': unread_notification_count,
    }

    return render(
        request,
        'accounts/dashboard.html',
        context
    )


# --------------------------------------------------
# MARK NOTIFICATION AS READ
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
def mark_notification_read(request, notification_id):

    notification = Notification.objects.filter(
        id=notification_id,
        recipient=request.user
    ).first()

    if notification is None:

        return render(
            request,
            'accounts/access_denied.html',
            status=403
        )

    notification.is_read = True

    notification.save(
        update_fields=['is_read']
    )

    return redirect('staff_dashboard')


# --------------------------------------------------
# STAFF PROJECT DETAIL
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('view_projects')
def staff_project_detail(request, project_id):

    assignment = request.user.project_assignments.filter(
        project_id=project_id,
        is_active=True
    ).exclude(
        project__status='completed'
    ).select_related(
        'project',
        'role'
    ).first()

    if assignment is None:

        return render(
            request,
            'accounts/access_denied.html',
            status=403
        )

    project = assignment.project

    context = {
        'project': project,
        'assignment': assignment,
    }

    return render(
        request,
        'accounts/project_detail.html',
        context
    )


# --------------------------------------------------
# STAFF PROFILE
# --------------------------------------------------

from django.core.paginator import Paginator

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
def staff_profile(request):

    user = request.user

    # All roles assigned to this staff member.
    roles = user.roles.all()

    # Only active assignments for non-completed projects.
    assignments = user.project_assignments.filter(
        is_active=True
    ).exclude(
        project__status='completed'
    ).select_related(
        'project',
        'role'
    )

    # Project assignments pagination: 5 projects per page.
    paginator = Paginator(assignments, 5)
    assignments = paginator.get_page(request.GET.get('page'))

    # Combined permissions from all assigned roles.
    permissions = get_user_permissions(user)

    context = {
        'profile_user': user,
        'roles': roles,
        'assignments': assignments,
        'permissions': permissions,
    }

    return render(
        request,
        'accounts/staff_profile.html',
        context
    )

# --------------------------------------------------
# USER LIST
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_users')
def user_list(request):

    users = User.objects.prefetch_related(
        'roles'
    ).order_by(
        'username'
    )

    context = {
        'users': users,
        'permissions': get_user_permissions(request.user),
        'active_nav': 'users',
        'dashboard_title': 'User Management',
    }

    return render(
        request,
        'accounts/user_list.html',
        context
    )


# --------------------------------------------------
# CREATE USER
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_users')
def user_create(request):

    roles = Role.objects.all().order_by(
        'name'
    )

    if request.method == 'POST':

        username = request.POST.get(
            'username',
            ''
        ).strip()

        email = request.POST.get(
            'email',
            ''
        ).strip()

        first_name = request.POST.get(
            'first_name',
            ''
        ).strip()

        last_name = request.POST.get(
            'last_name',
            ''
        ).strip()

        phone = request.POST.get(
            'phone',
            ''
        ).strip()

        password = request.POST.get(
            'password',
            ''
        )

        role_ids = request.POST.getlist(
            'roles'
        )

        if not username or not password:

            messages.error(
                request,
                'Username and password are required.'
            )

        elif User.objects.filter(
            username=username
        ).exists():

            messages.error(
                request,
                'Username already exists.'
            )

        elif email and User.objects.filter(
            email=email
        ).exists():

            messages.error(
                request,
                'Email already exists.'
            )

        else:

            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
                phone=phone,
            )

            user.roles.set(role_ids)

            messages.success(
                request,
                'User created successfully.'
            )

            return redirect('user_list')

    context = {
        'roles': roles,
    }

    return render(
        request,
        'accounts/user_form.html',
        context
    )


# --------------------------------------------------
# EDIT USER
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_users')
def user_edit(request, user_id):

    user_obj = get_object_or_404(
        User,
        id=user_id
    )

    roles = Role.objects.all().order_by(
        'name'
    )

    if request.method == 'POST':

        email = request.POST.get(
            'email',
            ''
        ).strip()

        if email and User.objects.filter(
            email=email
        ).exclude(
            id=user_obj.id
        ).exists():

            messages.error(
                request,
                'Email already exists.'
            )

        else:

            user_obj.email = email

            user_obj.first_name = request.POST.get(
                'first_name',
                ''
            ).strip()

            user_obj.last_name = request.POST.get(
                'last_name',
                ''
            ).strip()

            user_obj.phone = request.POST.get(
                'phone',
                ''
            ).strip()

            password = request.POST.get(
                'password',
                ''
            )

            if password:
                user_obj.set_password(password)

            role_ids = request.POST.getlist(
                'roles'
            )

            user_obj.save()

            user_obj.roles.set(
                role_ids
            )

            messages.success(
                request,
                'User updated successfully.'
            )

            return redirect('user_list')

    context = {
        'user_obj': user_obj,
        'roles': roles,
    }

    return render(
        request,
        'accounts/user_form.html',
        context
    )


# --------------------------------------------------
# DELETE USER
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_users')
def user_delete(request, user_id):

    user_obj = get_object_or_404(
        User,
        id=user_id
    )

    if request.method == 'POST':

        if user_obj == request.user:

            messages.error(
                request,
                'You cannot delete your own account.'
            )

            return redirect('user_list')

        user_obj.delete()

        messages.success(
            request,
            'User deleted successfully.'
        )

        return redirect('user_list')

    return render(
        request,
        'accounts/user_confirm_delete.html',
        {
            'user_obj': user_obj,
        }
    )


# ==================================================
# ADMIN CLIENT MANAGEMENT
# ==================================================


# --------------------------------------------------
# CLIENT MANAGEMENT LIST
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_admin_user, login_url='/staff/')
def client_management_list(request):

    status_filter = request.GET.get(
        'status',
        'all'
    )

    valid_statuses = [
        'pending',
        'approved',
        'revoked',
    ]

    clients = Client.objects.select_related(
        'user'
    ).prefetch_related(
        'projects'
    ).order_by(
        'user__username'
    )

    # Apply status filtering.
    if status_filter in valid_statuses:

        clients = clients.filter(
            access_status=status_filter
        )

    else:

        status_filter = 'all'

    # Client status counts.
    client_counts = {
        'all': Client.objects.count(),

        'pending': Client.objects.filter(
            access_status='pending'
        ).count(),

        'approved': Client.objects.filter(
            access_status='approved'
        ).count(),

        'revoked': Client.objects.filter(
            access_status='revoked'
        ).count(),
    }
    paginator = Paginator(clients, 10)
    page_number = request.GET.get('page')
    clients = paginator.get_page(page_number)

        # ----------------------------------------------
    # PASSWORD RESET REQUEST MANAGEMENT
    # ----------------------------------------------

    reset_status_filter = request.GET.get(
        'reset_status',
        'all'
    )

    valid_reset_statuses = [
        'pending',
        'approved',
        'rejected',
        'used',
    ]

    password_reset_requests = (
        ClientPasswordResetRequest.objects
        .select_related(
            'client',
            'client__user',
            'reviewed_by',
        )
        .order_by('-requested_at')
    )

    if reset_status_filter in valid_reset_statuses:

        password_reset_requests = password_reset_requests.filter(
            status=reset_status_filter
        )

    else:
        reset_status_filter = 'all'

    password_reset_counts = {
        'all': ClientPasswordResetRequest.objects.count(),

        'pending': ClientPasswordResetRequest.objects.filter(
            status='pending'
        ).count(),

        'approved': ClientPasswordResetRequest.objects.filter(
            status='approved'
        ).count(),

        'rejected': ClientPasswordResetRequest.objects.filter(
            status='rejected'
        ).count(),

        'used': ClientPasswordResetRequest.objects.filter(
            status='used'
        ).count(),
    }

    reset_paginator = Paginator(
        password_reset_requests,
        10
    )

    password_reset_requests = reset_paginator.get_page(
        request.GET.get('reset_page')
    )

    context = {
        'clients': clients,
        'client_counts': client_counts,
        'status_filter': status_filter,
        'permissions': get_user_permissions(request.user),
        'active_nav': 'clients',
        'dashboard_title': 'Client Management',
        'password_reset_requests': password_reset_requests,
        'password_reset_counts': password_reset_counts,
        'reset_status_filter': reset_status_filter,
    }

    return render(
        request,
        'accounts/client_management_list.html',
        context
    )


# --------------------------------------------------
# CREATE NEW CLIENT
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_admin_user, login_url='/staff/')
@require_POST
def client_management_create(request):

    first_name = request.POST.get(
        'first_name',
        ''
    ).strip()

    last_name = request.POST.get(
        'last_name',
        ''
    ).strip()

    email = request.POST.get(
        'email',
        ''
    ).strip().lower()

    phone = request.POST.get(
        'phone',
        ''
    ).strip()

    company_name = request.POST.get(
        'company_name',
        ''
    ).strip()

    address = request.POST.get(
        'address',
        ''
    ).strip()

    city = request.POST.get(
        'city',
        ''
    ).strip()

    state = request.POST.get(
        'state',
        ''
    ).strip()

    country = request.POST.get(
        'country',
        'India'
    ).strip() or 'India'

    password = request.POST.get(
        'password',
        ''
    )

    # Required field validation.
    if not first_name or not email or not password:

        messages.error(
            request,
            'First name, email and password are required.'
        )

        return redirect('client_management_list')

    # Check duplicate email.
    if User.objects.filter(
        email__iexact=email
    ).exists():

        messages.error(
            request,
            'This email address is already registered.'
        )

        return redirect('client_management_list')

    # Get Client role.
    client_role = Role.objects.filter(
        name='Client'
    ).first()

    if client_role is None:

        messages.error(
            request,
            'Client role does not exist. Please create it first.'
        )

        return redirect('client_management_list')

    try:

        with transaction.atomic():

            # Generate a unique username from email.
            base_username = email.split('@')[0]

            username = base_username
            counter = 1

            while User.objects.filter(
                username=username
            ).exists():

                username = f'{base_username}{counter}'
                counter += 1

            # Create user account.
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
                phone=phone,
                is_active=True,
            )

            # Assign Client role.
            user.roles.add(client_role)

            # Create Client profile.
            Client.objects.create(
                user=user,
                profile_photo=request.FILES.get('profile_photo'),
                company_name=company_name,
                address=address,
                city=city,
                state=state,
                country=country,
                access_status='pending',
                is_active=True,
            )

        log_activity(
            user=request.user,
            action='update',
            description=f'Created client account for {email}',
            request=request
        )

        messages.success(
            request,
            f'Client {first_name} created successfully. '
            'The account is waiting for approval.'
        )

    except IntegrityError:

        messages.error(
            request,
            'Unable to create the client. '
            'The username or email may already exist.'
        )

    return redirect('client_management_list')


# --------------------------------------------------
# CLIENT ACCESS STATUS
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_admin_user, login_url='/staff/')
@require_POST
def client_management_status(request, client_id):

    client = get_object_or_404(
        Client.objects.select_related('user'),
        id=client_id
    )

    new_status = request.POST.get(
        'status'
    )

    if new_status == 'approved':

        client.access_status = 'approved'
        client.is_active = True
        client.approved_at = timezone.now()
        client.approved_by = request.user

        message = 'Client access approved successfully.'

    elif new_status == 'revoked':

        client.access_status = 'revoked'
        client.is_active = False
        client.approved_at = None
        client.approved_by = None

        message = 'Client access revoked successfully.'

    else:

        messages.error(
            request,
            'Invalid client status.'
        )

        return redirect('client_management_list')

    client.save(
        update_fields=[
            'access_status',
            'is_active',
            'approved_at',
            'approved_by',
            'updated_at',
        ]
    )

    log_activity(
        user=request.user,
        action='update',
        description=(
            f'Changed client {client.user.email} '
            f'access status to {new_status}'
        ),
        request=request
    )

    messages.success(
        request,
        message
    )

    return redirect('client_management_list')


# --------------------------------------------------
# APPROVE CLIENT PASSWORD RESET REQUEST
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_admin_user, login_url='/staff/')
@require_POST
def client_password_reset_approve(request, request_id):

    reset_request = get_object_or_404(
        ClientPasswordResetRequest.objects.select_related(
            'client',
            'client__user',
        ),
        id=request_id
    )

    try:

        approve_and_send_password_reset(
            reset_request=reset_request,
            reviewed_by=request.user,
            http_request=request,
        )

        log_activity(
            user=request.user,
            action='update',
            description=(
                'Approved password reset request and sent email for '
                f'{reset_request.client.user.email}'
            ),
            request=request
        )

        messages.success(
            request,
            f'Password reset email sent successfully to '
            f'{reset_request.client.user.email}.'
        )

    except PasswordResetEmailError as exc:

        messages.error(
            request,
            str(exc)
        )

    return redirect('client_management_list')


# --------------------------------------------------
# REJECT CLIENT PASSWORD RESET REQUEST
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_admin_user, login_url='/staff/')
@require_POST
def client_password_reset_reject(request, request_id):

    reset_request = get_object_or_404(
        ClientPasswordResetRequest.objects.select_related(
            'client',
            'client__user',
        ),
        id=request_id
    )

    if reset_request.status != 'pending':

        messages.error(
            request,
            'Only pending password reset requests can be rejected.'
        )

        return redirect('client_management_list')

    reset_request.status = 'rejected'
    reset_request.reviewed_at = timezone.now()
    reset_request.reviewed_by = request.user

    reset_request.save(
        update_fields=[
            'status',
            'reviewed_at',
            'reviewed_by',
        ]
    )

    log_activity(
        user=request.user,
        action='update',
        description=(
            'Rejected password reset request for '
            f'{reset_request.client.user.email}'
        ),
        request=request
    )

    messages.warning(
        request,
        f'Password reset request for '
        f'{reset_request.client.user.email} was rejected.'
    )

    return redirect('client_management_list')


# --------------------------------------------------
# CLIENT MANAGEMENT DETAIL
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_admin_user, login_url='/staff/')
def client_management_detail(request, client_id):

    client = get_object_or_404(
        Client.objects.select_related(
            'user'
        ).prefetch_related(
            'projects__stages',
            'projects__assignments__user',
            'projects__assignments__role'
        ),
        id=client_id
    )

    # Hide completed projects from active client management.
    projects = client.projects.exclude(
        status='completed'
    ).order_by(
        '-created_at'
    )

    context = {
        'client': client,
        'projects': projects,
        'permissions': get_user_permissions(request.user),
        'active_nav': 'clients',
        'dashboard_title': 'Client Details',
    }

    return render(
        request,
        'accounts/client_management_detail.html',
        context
    )


# --------------------------------------------------
# EDIT CLIENT
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_admin_user, login_url='/staff/')
def client_management_edit(request, client_id):

    client = get_object_or_404(
        Client.objects.select_related('user'),
        id=client_id
    )

    user = client.user

    error = None

    if request.method == 'POST':

        email = request.POST.get(
            'email',
            ''
        ).strip()

        # Check duplicate email.
        if User.objects.filter(
            email__iexact=email
        ).exclude(
            id=user.id
        ).exists():

            error = 'This email address is already registered.'

        else:

            user.first_name = request.POST.get(
                'first_name',
                ''
            ).strip()

            user.last_name = request.POST.get(
                'last_name',
                ''
            ).strip()

            user.email = email

            user.phone = request.POST.get(
                'phone',
                ''
            ).strip()

            user.is_active = (
                request.POST.get('user_is_active') == 'on'
            )

            user.save()

            # Handle profile photo upload or removal.
            new_photo = request.FILES.get('profile_photo')

            if new_photo:
                client.profile_photo = new_photo

            elif request.POST.get('remove_profile_photo') == 'on':
                client.profile_photo.delete(save=False)
                client.profile_photo = None

            client.company_name = request.POST.get(
                'company_name',
                ''
            ).strip()

            client.address = request.POST.get(
                'address',
                ''
            ).strip()

            client.city = request.POST.get(
                'city',
                ''
            ).strip()

            client.state = request.POST.get(
                'state',
                ''
            ).strip()

            client.country = request.POST.get(
                'country',
                ''
            ).strip()

            client.is_active = (
                request.POST.get('client_is_active') == 'on'
            )

            client.save()

            return redirect(
                'client_management_detail',
                client_id=client.id
            )

    context = {
        'client': client,
        'error': error,
        'permissions': get_user_permissions(request.user),
        'active_nav': 'clients',
        'dashboard_title': 'Edit Client',
    }

    return render(
        request,
        'accounts/client_management_edit.html',
        context
    )


# --------------------------------------------------
# CLIENT PROJECT TRANSFER
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_admin_user, login_url='/staff/')
def client_project_transfer(request, client_id, project_id):

    client = get_object_or_404(
        Client,
        id=client_id
    )

    # Completed projects cannot be transferred through
    # active client management.
    project = get_object_or_404(
        Project.objects.exclude(status='completed'),
        id=project_id,
        client=client
    )

    available_clients = Client.objects.exclude(
        id=client.id
    ).select_related(
        'user'
    ).order_by(
        'user__username'
    )

    error = None

    if request.method == 'POST':

        new_client_id = request.POST.get(
            'new_client'
        )

        new_client = get_object_or_404(
            Client,
            id=new_client_id
        )

        if new_client.id == client.id:

            error = 'Please select a different client.'

        else:

            project.client = new_client

            project.save(
                update_fields=[
                    'client',
                    'updated_at'
                ]
            )

            return redirect(
                'client_management_detail',
                client_id=client.id
            )

    context = {
        'client': client,
        'project': project,
        'available_clients': available_clients,
        'error': error,
        'permissions': get_user_permissions(request.user),
        'active_nav': 'clients',
        'dashboard_title': 'Transfer Project',
    }

    return render(
        request,
        'accounts/client_project_transfer.html',
        context
    )


# --------------------------------------------------
# REMOVE CLIENT PROJECT ACCESS
# --------------------------------------------------

@login_required(login_url='/staff/')
@user_passes_test(is_admin_user, login_url='/staff/')
def client_project_remove_access(request, client_id, project_id):

    client = get_object_or_404(
        Client,
        id=client_id
    )

    # Completed projects cannot be modified through
    # active client management.
    project = get_object_or_404(
        Project.objects.exclude(status='completed'),
        id=project_id,
        client=client
    )

    if request.method == 'POST':

        project.client = None

        project.save(
            update_fields=[
                'client',
                'updated_at'
            ]
        )

        return redirect(
            'client_management_detail',
            client_id=client.id
        )

    context = {
        'client': client,
        'project': project,
        'permissions': get_user_permissions(request.user),
        'active_nav': 'clients',
        'dashboard_title': 'Remove Project Access',
    }

    return render(
        request,
        'accounts/client_project_remove_access.html',
        context
    )
