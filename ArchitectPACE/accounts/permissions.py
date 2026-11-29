
from functools import wraps
from django.shortcuts import render



ROLE_PERMISSIONS = {

    'Admin': [
        'view_projects',
        'manage_projects',
        'manage_users',
        'manage_assignments',
        'manage_stages',
        'manage_tasks',
        'manage_media',
        'manage_documents',
        'manage_reports',
        'manage_issues',
        'manage_resources',
        'manage_billing',
        'view_financials',
        'view_client_portal',
        'view_communication',
        'send_messages',
        'view_project_overview',
        'manage_project_overview',
    ],

    'Architect': [
        'view_projects',
        'manage_stages',
        'manage_tasks',
        'manage_media',
        'manage_documents',
        'manage_reports',
        'manage_issues',
        'view_client_portal',
        'view_communication',
        'view_project_overview',
        'manage_project_overview',
    ],

    'Civil Engineer': [
        'view_projects',
        'manage_stages',
        'manage_tasks',
        'manage_media',
        'manage_documents',
        'manage_reports',
        'manage_issues',
        'view_communication',
        'view_project_overview',
        'manage_project_overview',
    ],

    'Project Manager': [
        'view_projects',
        'manage_projects',
        'manage_assignments',
        'manage_stages',
        'manage_tasks',
        'manage_media',
        'manage_documents',
        'manage_reports',
        'manage_issues',
        'manage_resources',
        'view_client_portal',
        'view_communication',
        'send_messages',
        'view_project_overview',
        'manage_project_overview',
    ],

    'Site Manager': [
        'view_projects',
        'manage_tasks',
        'manage_media',
        'manage_reports',
        'manage_issues',
        'manage_resources',
        'view_communication',
        'view_project_overview',
    ],

    'Site Engineer': [
        'view_projects',
        'manage_tasks',
        'manage_media',
        'manage_reports',
        'manage_issues',
        'update_stage_progress',
        'view_communication',
        'view_project_overview',
    ],

    'Accountant': [
        'view_projects',
        'manage_billing',
        'view_financials',
        'view_communication',
        'view_project_overview',
    ],

    'Employee': [
        'view_projects',
        'manage_tasks',
        'manage_media',
        'manage_documents',
        'manage_reports',
        'view_communication',
        'view_project_overview',
    ],

    'Client': [
        'view_client_portal',
    ],
}


def get_user_permissions(user):

    permissions = set()

    user_roles = user.roles.all()

    for role in user_roles:

        role_permissions = ROLE_PERMISSIONS.get(
            role.name,
            []
        )

        permissions.update(role_permissions)

    return permissions


def user_has_permission(user, permission):

    if not user.is_authenticated:
        return False

    permissions = get_user_permissions(user)

    return permission in permissions


def permission_required(permission):

    def decorator(view_func):

        @wraps(view_func)
        def wrapper(request, *args, **kwargs):

            if not request.user.is_authenticated:
                return render(
                    request,
                    'accounts/access_denied.html',
                    status=403
                )

            if not user_has_permission(
                request.user,
                permission
            ):
                return render(
                    request,
                    'accounts/access_denied.html',
                    status=403
                )

            return view_func(
                request,
                *args,
                **kwargs
            )

        return wrapper

    return decorator
