from django.urls import path

from . import views


urlpatterns = [

    path(
        'project/<int:project_id>/',
        views.tasks_dashboard,
        name='tasks_dashboard'
    ),

    path(
        'project/<int:project_id>/create/',
        views.create_task,
        name='create_task'
    ),

    path(
        'project/<int:project_id>/task/<int:task_id>/',
        views.task_detail,
        name='task_detail'
    ),

    path(
        'project/<int:project_id>/task/<int:task_id>/edit/',
        views.edit_task,
        name='edit_task'
    ),

    path(
        'project/<int:project_id>/task/<int:task_id>/delete/',
        views.delete_task,
        name='delete_task'
    ),

    path(
    'project/<int:project_id>/task/<int:task_id>/progress/',
    views.update_task_progress,
    name='update_task_progress'
    ),

    path(
    '',
    views.tasks_projects_dashboard,
    name='tasks_projects_dashboard'
),

]