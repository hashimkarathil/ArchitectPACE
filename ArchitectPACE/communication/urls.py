from django.urls import path
from . import views

app_name = 'communication'

urlpatterns = [
path(
'',
views.communication_dashboard,
name='communication_dashboard',
),

path(
    'project/<int:project_id>/',
    views.project_messages,
    name='project_messages',
),

path(
    'project/<int:project_id>/clear/',
    views.clear_project_chat,
    name='clear_project_chat',
),

# Admin - Manage project chat members
path(
    'project/<int:project_id>/manage-access/',
    views.manage_chat_access,
    name='manage_chat_access',
),

# Admin - Remove project chat member
path(
    'project/<int:project_id>/remove-access/<int:user_id>/',
    views.remove_chat_access,
    name='remove_chat_access',
),

]