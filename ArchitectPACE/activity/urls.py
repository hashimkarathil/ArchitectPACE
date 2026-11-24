
from django.urls import path
from . import views

app_name = 'activity'

urlpatterns = [
    path(
        'history/',
        views.activity_history,
        name='activity_history'
    ),
]
