from django.urls import path

from . import views


urlpatterns = [

    path(
        '',
        views.assignment_list,
        name='assignment_list'
    ),

    path(
        'project/<int:project_id>/',
        views.project_assignment_list,
        name='project_assignment_list'
    ),

    path(
        'project/<int:project_id>/create/',
        views.assignment_create,
        name='project_assignment_create'
    ),

    path(
        'create/',
        views.assignment_create,
        name='assignment_create'
    ),

    path(
        '<int:assignment_id>/edit/',
        views.assignment_edit,
        name='assignment_edit'
    ),

    path(
        '<int:assignment_id>/delete/',
        views.assignment_delete,
        name='assignment_delete'
    ),

]