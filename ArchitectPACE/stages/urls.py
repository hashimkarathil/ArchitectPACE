
from django.urls import path
from . import views

app_name = 'stages'

urlpatterns = [
    path(
        '',
        views.stages_projects_dashboard,
        name='stages_projects_dashboard',
    ),
    path(
        'project/<int:project_id>/',
        views.stages_dashboard,
        name='stages_dashboard',
    ),
    path(
        'project/<int:project_id>/stage/<int:stage_id>/progress/',
        views.update_stage_progress,
        name='update_stage_progress',
    ),
    path(
        'project/<int:project_id>/stage/create/',
        views.create_stage,
        name='create_stage'
    ),
]
