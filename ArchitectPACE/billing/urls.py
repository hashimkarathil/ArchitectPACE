from django.urls import path
from . import views
from .views import invoice_detail


urlpatterns = [

    path(
        '',
        views.billing_dashboard,
        name='billing_dashboard'
    ),

    path(
        'project/<int:project_id>/',
        views.project_billing_dashboard,
        name='project_billing_dashboard'
    ),

    path(
        'project/<int:project_id>/create/',
        views.create_invoice,
        name='create_invoice'
    ),

    path(
        'project/<int:project_id>/invoice/<int:invoice_id>/payment/',
        views.create_payment,
        name='create_payment'
    ),

    path(
    'projects/<int:project_id>/invoices/<int:invoice_id>/',
    views.invoice_detail,
    name='invoice_detail'
    ),

    path(
    'projects/<int:project_id>/invoices/<int:invoice_id>/pdf/',
    views.invoice_pdf,
    name='invoice_pdf'
),


path(
    'financial-reports/',
    views.financial_reports_projects_dashboard,
    name='financial_reports_projects_dashboard'
),

path(
    'financial-reports/project/<int:project_id>/',
    views.project_financial_analytics,
    name='project_financial_analytics',
),
]