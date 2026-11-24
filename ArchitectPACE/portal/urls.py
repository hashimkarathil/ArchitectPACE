
from django.urls import path
from . import views


urlpatterns = [
    # Client authentication
    path('', views.client_login, name='client_login'),
    path('logout/', views.client_logout, name='client_logout'),

    # Client password reset
    path(
        'password-reset/',
        views.client_password_reset_request,
        name='client_password_reset_request'
    ),
    path(
        'password-reset/<uidb64>/<token>/',
        views.client_password_reset_confirm,
        name='client_password_reset_confirm'
    ),
    path(
        'password-reset/complete/',
        views.client_password_reset_complete,
        name='client_password_reset_complete'
    ),

    # Client dashboard
    path('dashboard/', views.client_dashboard, name='client_dashboard'),

    # Projects
    path('projects/', views.client_projects, name='client_projects'),
    path(
        'project/<int:project_id>/',
        views.project_detail,
        name='project_detail'
    ),
    path(
        'project/<int:project_id>/messages/',
        views.client_project_messages,
        name='client_project_messages'
    ),
    path(
        'project/<int:project_id>/media/',
        views.client_project_media_gallery,
        name='client_project_media_gallery'
    ),

    # Project history
    path(
        'project-history/',
        views.client_project_history,
        name='client_project_history'
    ),
    path(
        'project-history/<int:project_id>/',
        views.client_project_history_detail,
        name='client_project_history_detail'
    ),

    # Notifications
    path(
        'notifications/<int:notification_id>/read/',
        views.mark_client_notification_read,
        name='mark_client_notification_read'
    ),

    # Profile and invoices
    path('profile/', views.client_profile, name='client_profile'),
    path('invoices/', views.client_invoices, name='client_invoices'),
]
