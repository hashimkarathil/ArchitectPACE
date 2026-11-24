
from django.urls import path
from . import views

app_name = 'issues'

urlpatterns = [
    path(
        '',
        views.issues_projects_dashboard,
        name='issues_projects_dashboard'
    ),

    path(
        'project/<int:project_id>/',
        views.issues_dashboard,
        name='issues_dashboard'
    ),

    path(
        'project/<int:project_id>/add/',
        views.issue_create,
        name='issue_create'
    ),

    path(
    'project/<int:project_id>/issue/<int:issue_id>/update/',
    views.issue_update,
    name='issue_update'
),
]
