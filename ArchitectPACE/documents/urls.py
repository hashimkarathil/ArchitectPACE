
from django.urls import path
from . import views

app_name = 'documents'

urlpatterns = [
    path(
        '',
        views.documents_projects_dashboard,
        name='documents_projects_dashboard',
    ),
    path(
        'project/<int:project_id>/',
        views.documents_dashboard,
        name='documents_dashboard',
    ),
    path(
        'project/<int:project_id>/upload/',
        views.upload_document,
        name='upload_document',
    ),


    path(
        'project/<int:project_id>/document/<int:document_id>/edit/',
        views.update_document,
        name='update_document',
    ),
    path(
        'project/<int:project_id>/document/<int:document_id>/delete/',
        views.delete_document,
        name='delete_document',
    ),

]