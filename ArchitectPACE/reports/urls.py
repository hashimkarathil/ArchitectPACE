from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [

    path(
    '',
    views.reports_projects_dashboard,
    name='reports_projects_dashboard'
    ),

    path(
        'project/<int:project_id>/',
        views.reports_dashboard,
        name='reports_dashboard'
    ),

    path(
        'project/<int:project_id>/create/',
        views.create_daily_report,
        name='create_daily_report'
    ),

    path(
        'project/<int:project_id>/report/<int:report_id>/',
        views.report_detail,
        name='report_detail'
    ),

    path(
        'project/<int:project_id>/report/<int:report_id>/edit/',
        views.edit_daily_report,
        name='edit_daily_report'
    ),


    path(
        'project/<int:project_id>/report/<int:report_id>/delete/',
        views.delete_daily_report,
        name='delete_daily_report'
    ),

    path(
    'project/<int:project_id>/export/csv/',
    views.export_reports_csv,
    name='export_reports_csv'
    ),

    path(
    'project/<int:project_id>/export/pdf/',
    views.export_reports_pdf,
    name='export_reports_pdf'
    ),


]
