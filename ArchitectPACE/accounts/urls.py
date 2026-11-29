
from django.urls import path
from . import views


urlpatterns = [
    path('', views.staff_login, name='staff_login'),
    path('dashboard/', views.staff_dashboard, name='staff_dashboard'),

    path('profile/', views.staff_profile, name='staff_profile'),
    path('notifications/<int:notification_id>/read/', views.mark_notification_read, name='mark_notification_read'),
    path('project/<int:project_id>/', views.staff_project_detail, name='staff_project_detail'),
    path('logout/', views.staff_logout, name='staff_logout'),

    # User Management
    path('users/', views.user_list, name='user_list'),
    path('users/create/', views.user_create, name='user_create'),
    path('users/<int:user_id>/edit/', views.user_edit, name='user_edit'),
    path('users/<int:user_id>/delete/', views.user_delete, name='user_delete'),

    # Client Management
    path('clients/', views.client_management_list, name='client_management_list'),
    path('clients/create/', views.client_management_create, name='client_management_create'),
    path('clients/<int:client_id>/status/', views.client_management_status, name='client_management_status'),
    path('clients/<int:client_id>/', views.client_management_detail, name='client_management_detail'),
    path('clients/<int:client_id>/edit/', views.client_management_edit, name='client_management_edit'),
    path('clients/<int:client_id>/projects/<int:project_id>/transfer/', views.client_project_transfer, name='client_project_transfer'),
    path('clients/<int:client_id>/projects/<int:project_id>/remove-access/', views.client_project_remove_access, name='client_project_remove_access'),
    # Client Password Reset Management
    path( 'clients/password-reset/<int:request_id>/approve/',views.client_password_reset_approve, name='client_password_reset_approve'),
    path( 'clients/password-reset/<int:request_id>/reject/', views.client_password_reset_reject,name='client_password_reset_reject'),
]
