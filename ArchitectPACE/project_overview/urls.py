
from django.urls import path
from . import views

app_name = 'project_overview'

urlpatterns = [

    path(
        '',
        views.project_overview_projects_dashboard,
        name='project_overview_projects_dashboard'
    ),

    path(
        'project/<int:project_id>/',
        views.project_overview_detail,
        name='project_overview_detail'
    ),

    path(
        'project/<int:project_id>/create/',
        views.project_overview_create,
        name='project_overview_create'
    ),

    path(
        'project/<int:project_id>/edit/',
        views.project_overview_update,
        name='project_overview_update'
    ),

]
