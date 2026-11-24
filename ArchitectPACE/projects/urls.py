from django.urls import path
from . import views


urlpatterns = [
    path(
    'dashboard/',
    views.project_management_dashboard,
    name='project_management_dashboard'
    ),


    path(
        '',
        views.project_list,
        name='project_list'
    ),

    path(
        'create/',
        views.project_create,
        name='project_create'
    ),

    path(
        '<int:project_id>/',
        views.project_detail,
        name='staff_project_detail'
    ),

    path(
        '<int:project_id>/edit/',
        views.project_edit,
        name='project_edit'
    ),

    path(
        '<int:project_id>/delete/',
        views.project_delete,
        name='project_delete'
    ),

    path(
    'history/',
    views.project_history,
    name='project_history'
    ),

]