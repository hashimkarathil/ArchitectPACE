from django.urls import path
from . import views

app_name = 'resources'

urlpatterns = [
    path(
        '',
        views.resources_projects_dashboard,
        name='resources_projects_dashboard'
    ),

    path(
        'project/<int:project_id>/',
        views.resources_dashboard,
        name='resources_dashboard'
    ),

    path(
        'project/<int:project_id>/add/',
        views.resource_create,
        name='resource_create'
    ),

    path(
        'project/<int:project_id>/resource/<int:resource_id>/transaction/',
        views.resource_transaction_create,
        name='resource_transaction_create'
    ),

    path(
        'project/<int:project_id>/transaction/<int:transaction_id>/edit/',
        views.resource_transaction_edit,
        name='resource_transaction_edit'
    ),

    path(
        'project/<int:project_id>/transaction/<int:transaction_id>/delete/',
        views.resource_transaction_delete,
        name='resource_transaction_delete'
    ),

    path(
        'project/<int:project_id>/resource/<int:resource_id>/edit/',
        views.resource_update,
        name='resource_update'
    ),


    path(
        'project/<int:project_id>/resource/<int:resource_id>/delete/',
        views.resource_delete,
        name='resource_delete'
    ),
]
