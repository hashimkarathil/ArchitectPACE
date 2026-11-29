
from django.urls import path
from . import views

app_name = 'billing'

urlpatterns = [
    # Billing Dashboard
    path(
        '',
        views.billing_dashboard,
        name='billing_dashboard'
    ),

    # Project Billing Dashboard
    path(
        'project/<int:project_id>/',
        views.project_billing_dashboard,
        name='project_billing_dashboard'
    ),

    # Create Invoice
    path(
        'project/<int:project_id>/create/',
        views.create_invoice,
        name='create_invoice'
    ),

    # Record Invoice Payment
    path(
        'project/<int:project_id>/invoice/<int:invoice_id>/payment/',
        views.create_payment,
        name='create_payment'
    ),

    # Invoice Details
    path(
        'projects/<int:project_id>/invoices/<int:invoice_id>/',
        views.invoice_detail,
        name='invoice_detail'
    ),

    # Invoice PDF
    path(
        'projects/<int:project_id>/invoices/<int:invoice_id>/pdf/',
        views.invoice_pdf,
        name='invoice_pdf'
    ),

    # Financial Reports - Projects Dashboard
    path(
        'financial-reports/',
        views.financial_reports_projects_dashboard,
        name='financial_reports_projects_dashboard'
    ),

    # Project Financial Analytics
    path(
        'financial-reports/project/<int:project_id>/',
        views.project_financial_analytics,
        name='project_financial_analytics'
    ),
]
