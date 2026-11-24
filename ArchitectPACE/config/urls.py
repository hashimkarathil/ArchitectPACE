"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import include, path
from django.conf import settings
from django.conf.urls.static import static



urlpatterns = [
    path('admin/', admin.site.urls),
    path('portal/', include('portal.urls')),
    path('staff/', include('accounts.urls')),
    path('staff/projects/', include('projects.urls')),
    path('staff/communication/', include('communication.urls')),
    path('staff/assignments/', include('assignments.urls')),
    path('staff/billing/', include('billing.urls')),
    path('staff/tasks/', include('tasks.urls')),
    path('staff/stages/', include('stages.urls')),
    path('staff/media/', include('media.urls')),
    path('staff/documents/', include('documents.urls')),
    path('staff/reports/', include('reports.urls')),
    path('staff/issues/', include('issues.urls')),
    path('staff/resources/', include('resources.urls')),
    path('staff/activity/', include('activity.urls')),
    path('staff/project-overview/', include('project_overview.urls')),

    # REST API
    path('api/', include('api.urls')),
]



if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )