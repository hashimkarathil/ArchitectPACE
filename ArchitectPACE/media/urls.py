
from django.urls import path
from . import views

app_name = 'media'

urlpatterns = [
    path(
        '',
        views.media_projects_dashboard,
        name='media_projects_dashboard',
    ),

    path(
        'project/<int:project_id>/',
        views.media_dashboard,
        name='media_dashboard',
    ),

    path(
        'project/<int:project_id>/upload/',
        views.upload_project_media,
        name='upload_project_media',
    ),

    path(
        'project/<int:project_id>/media/<int:media_id>/edit/',
        views.update_media,
        name='update_media',
    ),

    path(
        'project/<int:project_id>/media/<int:media_id>/delete/',
        views.delete_media,
        name='delete_media',
    ),
]
