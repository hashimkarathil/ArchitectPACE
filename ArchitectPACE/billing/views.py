
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import get_object_or_404, render, redirect
from django.http import HttpResponse
from django.core.paginator import Paginator
from accounts.permissions import (
    permission_required,
    get_user_permissions,
)
from accounts.views import is_staff_user
from assignments.models import ProjectAssignment
from projects.models import Project
from stages.models import ProjectStage
from resources.models import Resource
from .forms import InvoiceForm, InvoiceItemForm, PaymentForm
from .models import Invoice
from activity.utils import log_activity
from io import BytesIO
from decimal import Decimal
from django.db.models import (
    Sum,
    F,
    DecimalField,
    ExpressionWrapper,
)

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle,
)
from reportlab.lib.units import mm

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from reportlab.pdfgen import canvas


# ==========================================================
# HELPER FUNCTIONS
# ==========================================================

def get_active_project_or_404(project_id):
    """
    Return a project only if it is not completed.

    Completed projects cannot be accessed through active
    Billing pages, including by Admin users.
    """

    return get_object_or_404(
        Project.objects.exclude(status='completed'),
        id=project_id
    )


# ==========================================================
# BILLING PROJECTS DASHBOARD
# ==========================================================
@login_required(login_url='/staff/')
@user_passes_test(
    is_staff_user,
    login_url='/staff/'
)
@permission_required('manage_billing')
def billing_dashboard(request):

    is_admin = request.user.roles.filter(
        name='Admin'
    ).exists()

    if is_admin:
        projects = Project.objects.exclude(
            status='completed'
        )

    else:
        assigned_project_ids = ProjectAssignment.objects.filter(
            user=request.user,
            is_active=True
        ).values_list(
            'project_id',
            flat=True
        )

        projects = Project.objects.filter(
            id__in=assigned_project_ids
        ).exclude(
            status='completed'
        )

    projects = projects.order_by(
        '-updated_at',
        '-id'
    )

    paginator = Paginator(projects, 10)

    projects = paginator.get_page(
        request.GET.get('page')
    )

    context = {
        'projects': projects,
        'active_nav': 'billing',
        'dashboard_title': 'Billing',
        'permissions': get_user_permissions(request.user),
    }

    return render(
        request,
        'billing/projects_dashboard.html',
        context
    )


# ==========================================================
# FINANCIAL REPORTS PROJECTS DASHBOARD
# ==========================================================
@login_required(login_url='/staff/')
@user_passes_test(
    is_staff_user,
    login_url='/staff/'
)
@permission_required('view_financials')
def financial_reports_projects_dashboard(request):

    is_admin = request.user.roles.filter(
        name='Admin'
    ).exists()

    if is_admin:
        projects = Project.objects.exclude(
            status='completed'
        )

    else:
        assigned_project_ids = ProjectAssignment.objects.filter(
            user=request.user,
            is_active=True
        ).values_list(
            'project_id',
            flat=True
        )

        projects = Project.objects.filter(
            id__in=assigned_project_ids
        ).exclude(
            status='completed'
        )

    projects = projects.order_by(
        '-updated_at',
        '-id'
    )

    paginator = Paginator(projects, 10)

    projects = paginator.get_page(
        request.GET.get('page')
    )

    context = {
        'projects': projects,
        'active_nav': 'financial_reports',
        'dashboard_title': 'Financial Reports',
        'permissions': get_user_permissions(request.user),
    }

    return render(
        request,
        'billing/financial_reports_projects.html',
        context
    )
# ==========================================================
# PROJECT FINANCIAL ANALYTICS
# ==========================================================

@login_required(login_url='/staff/')
@user_passes_test(
    is_staff_user,
    login_url='/staff/'
)
@permission_required('view_financials')
def project_financial_analytics(request, project_id):

    is_admin = request.user.roles.filter(
        name='Admin'
    ).exists()

    project = get_active_project_or_404(
        project_id
    )

    if not is_admin:

        assigned_project_ids = ProjectAssignment.objects.filter(
            user=request.user,
            is_active=True
        ).values_list(
            'project_id',
            flat=True
        )

        if project.id not in assigned_project_ids:

            return render(
                request,
                'accounts/access_denied.html',
                status=403
            )

    # ------------------------------------------------------
    # STAGE ANALYTICS
    # ------------------------------------------------------

    stages = ProjectStage.objects.filter(
        project=project
    ).order_by(
        'order'
    )

    stage_labels = [
        stage.name for stage in stages
    ]

    stage_progress = [
        stage.progress for stage in stages
    ]

    stage_statuses = [
        stage.get_status_display()
        for stage in stages
    ]

    # ------------------------------------------------------
    # RESOURCE AND STOCK ANALYTICS
    # ------------------------------------------------------

    resources = Resource.objects.filter(
        project=project
    )

    stock_value = resources.aggregate(
        total=Sum(
            ExpressionWrapper(
                F('quantity') * F('unit_cost'),
                output_field=DecimalField(
                    max_digits=20,
                    decimal_places=2
                )
            )
        )
    )['total'] or Decimal('0.00')

    total_resources = resources.count()

    low_stock_count = resources.filter(
        quantity__lte=F('minimum_stock')
    ).count()

    stock_labels = list(
        resources.values_list(
            'name',
            flat=True
        )
    )

    stock_quantities = [
        float(resource.quantity)
        for resource in resources
    ]

    stock_values = [
        float(resource.total_value)
        for resource in resources
    ]

    resource_type_labels = [
        label
        for value, label in Resource.RESOURCE_TYPE_CHOICES
        if resources.filter(
            resource_type=value
        ).exists()
    ]

    resource_type_counts = [
        resources.filter(
            resource_type=value
        ).count()
        for value, label in Resource.RESOURCE_TYPE_CHOICES
        if resources.filter(
            resource_type=value
        ).exists()
    ]

    # ------------------------------------------------------
    # CONTEXT
    # ------------------------------------------------------

    context = {
        'project': project,
        'stages': stages,
        'stage_labels': stage_labels,
        'stage_progress': stage_progress,
        'stage_statuses': stage_statuses,
        'stock_value': stock_value,
        'total_resources': total_resources,
        'low_stock_count': low_stock_count,
        'stock_labels': stock_labels,
        'stock_quantities': stock_quantities,
        'stock_values': stock_values,
        'resource_type_labels': resource_type_labels,
        'resource_type_counts': resource_type_counts,
        'resources': resources,
    }

    return render(
        request,
        'billing/project_financial_analytics.html',
        context
    )


# ==========================================================
# PROJECT BILLING DASHBOARD
# ==========================================================

@login_required(login_url='/staff/')
@user_passes_test(
    is_staff_user,
    login_url='/staff/'
)
@permission_required('manage_billing')
def project_billing_dashboard(request, project_id):

    project = get_active_project_or_404(
        project_id
    )

    is_admin = request.user.roles.filter(
        name='Admin'
    ).exists()

    assignment = None

    if not is_admin:

        assignment = ProjectAssignment.objects.filter(
            project=project,
            user=request.user,
            is_active=True
        ).first()

        if not assignment:

            return render(
                request,
                'accounts/access_denied.html',
                status=403
            )

    invoices = project.invoices.all().prefetch_related(
        'payments',
        'items'
    ).order_by(
        '-invoice_date',
        '-created_at'
    )

    total_invoiced = sum(
        invoice.total_amount
        for invoice in invoices
    )

    total_paid = sum(
        invoice.amount_paid
        for invoice in invoices
    )

    total_balance = sum(
        invoice.balance_due
        for invoice in invoices
    )

    context = {
        'project': project,
        'assignment': assignment,
        'invoices': invoices,
        'total_invoiced': total_invoiced,
        'total_paid': total_paid,
        'total_balance': total_balance,
        'permissions': get_user_permissions(request.user),
    }

    return render(
        request,
        'billing/dashboard.html',
        context
    )


# ==========================================================
# CREATE INVOICE
# ==========================================================

@login_required(login_url='/staff/')
@user_passes_test(
    is_staff_user,
    login_url='/staff/'
)
@permission_required('manage_billing')
def create_invoice(request, project_id):

    project = get_active_project_or_404(
        project_id
    )

    if request.method == 'POST':

        invoice_form = InvoiceForm(
            request.POST
        )

        item_form = InvoiceItemForm(
            request.POST
        )

        if invoice_form.is_valid() and item_form.is_valid():

            invoice = invoice_form.save(
                commit=False
            )

            invoice.project = project
            invoice.client = project.client
            invoice.created_by = request.user

            invoice.save()

            item = item_form.save(
                commit=False
            )

            item.invoice = invoice

            item.save()

            log_activity(
                user=request.user,
                action='create',
                description=(
                    f'Created invoice: {invoice.invoice_number} '
                    f'for project {project.name}'
                ),
                project=project,
                request=request
            )

            return redirect(
                'project_billing_dashboard',
                project_id=project.id
            )

    else:

        invoice_form = InvoiceForm()
        item_form = InvoiceItemForm()

    return render(
        request,
        'billing/create_invoice.html',
        {
            'project': project,
            'form': invoice_form,
            'item_form': item_form,
        }
    )


# ==========================================================
# CREATE PAYMENT
# ==========================================================

@login_required(login_url='/staff/')
@user_passes_test(
    is_staff_user,
    login_url='/staff/'
)
@permission_required('manage_billing')
def create_payment(request, project_id, invoice_id):

    project = get_active_project_or_404(
        project_id
    )

    invoice = get_object_or_404(
        Invoice,
        id=invoice_id,
        project=project
    )

    is_admin = request.user.roles.filter(
        name='Admin'
    ).exists()

    if not is_admin:

        assignment = ProjectAssignment.objects.filter(
            project=project,
            user=request.user,
            is_active=True
        ).first()

        if not assignment:

            return render(
                request,
                'accounts/access_denied.html',
                status=403
            )

    if request.method == 'POST':

        form = PaymentForm(
            request.POST,
            invoice=invoice
        )

        if form.is_valid():

            payment = form.save(
                commit=False
            )

            payment.invoice = invoice
            payment.received_by = request.user

            payment.save()

            log_activity(
                user=request.user,
                action='payment',
                description=(
                    f'Recorded payment of ₹{payment.amount} '
                    f'for invoice {invoice.invoice_number} '
                    f'in project {project.name}'
                ),
                project=project,
                request=request
            )

            return redirect(
                'project_billing_dashboard',
                project_id=project.id
            )

    else:

        form = PaymentForm(
            invoice=invoice
        )

    return render(
        request,
        'billing/create_payment.html',
        {
            'project': project,
            'invoice': invoice,
            'form': form,
        }
    )


# ==========================================================
# INVOICE DETAIL
# ==========================================================

@login_required(login_url='/staff/')
@user_passes_test(
    is_staff_user,
    login_url='/staff/'
)
@permission_required('manage_billing')
def invoice_detail(request, project_id, invoice_id):

    project = get_active_project_or_404(
        project_id
    )

    invoice = get_object_or_404(
        Invoice.objects.prefetch_related(
            'payments',
            'items'
        ),
        id=invoice_id,
        project=project
    )

    is_admin = request.user.roles.filter(
        name='Admin'
    ).exists()

    assignment = None

    if not is_admin:

        assignment = ProjectAssignment.objects.filter(
            project=project,
            user=request.user,
            is_active=True
        ).first()

        if not assignment:

            return render(
                request,
                'accounts/access_denied.html',
                status=403
            )

    payments = invoice.payments.all().order_by(
        '-payment_date',
        '-created_at'
    )

    items = invoice.items.all()

    context = {
        'project': project,
        'invoice': invoice,
        'payments': payments,
        'items': items,
        'assignment': assignment,
        'permissions': get_user_permissions(request.user),
    }

    return render(
        request,
        'billing/invoice_detail.html',
        context
    )


# ==========================================================
# INVOICE PDF FOOTER
# ==========================================================

def invoice_pdf_footer(canvas, doc):

    canvas.saveState()

    width, height = A4

    canvas.setStrokeColor(
        colors.HexColor('#D0D5DD')
    )

    canvas.line(
        15 * mm,
        12 * mm,
        width - 15 * mm,
        12 * mm
    )

    canvas.setFont(
        'Helvetica',
        8
    )

    canvas.setFillColor(
        colors.HexColor('#667085')
    )

    canvas.drawString(
        15 * mm,
        7 * mm,
        'ARCHITECTPACE'
    )

    canvas.drawCentredString(
        width / 2,
        7 * mm,
        'Generated by ArchitectPACE'
    )

    canvas.drawRightString(
        width - 15 * mm,
        7 * mm,
        f'Page {doc.page}'
    )

    canvas.restoreState()


# ==========================================================
# INVOICE PDF
# ==========================================================

@login_required(login_url='/staff/')
@user_passes_test(
    is_staff_user,
    login_url='/staff/'
)
@permission_required('manage_billing')
def invoice_pdf(request, project_id, invoice_id):

    project = get_active_project_or_404(
        project_id
    )

    invoice = get_object_or_404(
        Invoice.objects.prefetch_related(
            'payments',
            'items'
        ),
        id=invoice_id,
        project=project
    )

    is_admin = request.user.roles.filter(
        name='Admin'
    ).exists()

    if not is_admin:

        assignment = ProjectAssignment.objects.filter(
            project=project,
            user=request.user,
            is_active=True
        ).first()

        if not assignment:

            return render(
                request,
                'accounts/access_denied.html',
                status=403
            )

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'InvoiceTitle',
        parent=styles['Title'],
        alignment=TA_CENTER,
        fontSize=24,
        leading=28,
        spaceAfter=4,
        textColor=colors.HexColor('#1F3C88'),
    )

    subtitle_style = ParagraphStyle(
        'InvoiceSubtitle',
        parent=styles['Normal'],
        alignment=TA_CENTER,
        fontSize=10,
        textColor=colors.HexColor('#666666'),
        spaceAfter=12,
    )

    section_style = ParagraphStyle(
        'SectionStyle',
        parent=styles['Heading2'],
        fontSize=13,
        leading=16,
        textColor=colors.HexColor('#1F3C88'),
        spaceBefore=8,
        spaceAfter=8,
    )

    right_style = ParagraphStyle(
        'RightStyle',
        parent=styles['Normal'],
        alignment=TA_RIGHT,
    )

    elements = []

    # ------------------------------------------------------
    # HEADER
    # ------------------------------------------------------

    elements.append(
        Paragraph(
            'ARCHITECTPACE',
            title_style
        )
    )

    elements.append(
        Paragraph(
            'Project Management & Client Portal',
            subtitle_style
        )
    )

    elements.append(
        Spacer(1, 10)
    )

    # ------------------------------------------------------
    # INVOICE INFORMATION
    # ------------------------------------------------------

    invoice_info = [
        [
            Paragraph(
                f'<b>Invoice:</b> {invoice.invoice_number}',
                styles['Normal']
            ),
            Paragraph(
                f'<b>Status:</b> {invoice.get_status_display()}',
                right_style
            ),
        ],
        [
            Paragraph(
                f'<b>Invoice Date:</b> {invoice.invoice_date}',
                styles['Normal']
            ),
            Paragraph(
                f'<b>Due Date:</b> {invoice.due_date}',
                right_style
            ),
        ],
    ]

    invoice_table = Table(
        invoice_info,
        colWidths=[
            90 * mm,
            90 * mm
        ]
    )

    invoice_table.setStyle(
        TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ])
    )

    elements.append(invoice_table)

    elements.append(
        Spacer(1, 15)
    )

    # ------------------------------------------------------
    # PROJECT / CLIENT
    # ------------------------------------------------------

    project_client = [
        [
            Paragraph(
                '<b>Project</b>',
                styles['Normal']
            ),
            Paragraph(
                '<b>Client</b>',
                styles['Normal']
            ),
        ],
        [
            Paragraph(
                f'{project.name}',
                styles['Normal']
            ),
            Paragraph(
                f'{invoice.client.user.username}',
                styles['Normal']
            ),
        ],
    ]

    project_table = Table(
        project_client,
        colWidths=[
            90 * mm,
            90 * mm
        ]
    )

    project_table.setStyle(
        TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('BOX', (0, 0), (-1, -1), 0.5, colors.grey),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('PADDING', (0, 0), (-1, -1), 6),
        ])
    )

    elements.append(project_table)

    elements.append(
        Spacer(1, 15)
    )

    # ------------------------------------------------------
    # INVOICE ITEMS
    # ------------------------------------------------------

    item_data = [
        [
            'Description',
            'Quantity',
            'Amount',
        ]
    ]

    for item in invoice.items.all():

        item_data.append([
            str(item.description),
            str(item.quantity),
            f'₹{item.amount:.2f}',
        ])

    items_table = Table(
        item_data,
        colWidths=[
            100 * mm,
            30 * mm,
            50 * mm,
        ]
    )

    items_table.setStyle(
        TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ALIGN', (1, 1), (-1, -1), 'RIGHT'),
            ('PADDING', (0, 0), (-1, -1), 6),
        ])
    )

    elements.append(items_table)

    elements.append(
        Spacer(1, 15)
    )

    # ------------------------------------------------------
    # TOTALS
    # ------------------------------------------------------

    totals_data = [
        [
            'Subtotal',
            f'₹{invoice.subtotal:.2f}',
        ],
        [
            f'Tax ({invoice.tax_percentage}%)',
            f'₹{invoice.tax_amount:.2f}',
        ],
        [
            'Discount',
            f'₹{invoice.discount:.2f}',
        ],
        [
            '<b>Total</b>',
            f'<b>₹{invoice.total_amount:.2f}</b>',
        ],
        [
            'Amount Paid',
            f'₹{invoice.amount_paid:.2f}',
        ],
        [
            '<b>Balance Due</b>',
            f'<b>₹{invoice.balance_due:.2f}</b>',
        ],
    ]

    formatted_totals = []

    for label, value in totals_data:

        formatted_totals.append([
            Paragraph(
                label,
                styles['Normal']
            ),
            Paragraph(
                value,
                right_style
            ),
        ])

    totals_table = Table(
        formatted_totals,
        colWidths=[
            120 * mm,
            60 * mm
        ]
    )

    totals_table.setStyle(
        TableStyle([
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),

            ('BACKGROUND', (0, 3), (-1, 3), colors.HexColor('#F2F5FA')),
            ('BACKGROUND', (0, 5), (-1, 5), colors.HexColor('#EAF7EE')),

            ('LINEABOVE', (0, 3), (-1, 3), 1, colors.HexColor('#1F3C88')),
            ('LINEABOVE', (0, 5), (-1, 5), 1, colors.HexColor('#198754')),

            ('FONTNAME', (0, 3), (-1, 3), 'Helvetica-Bold'),
            ('FONTNAME', (0, 5), (-1, 5), 'Helvetica-Bold'),

            ('PADDING', (0, 0), (-1, -1), 7),
        ])
    )

    elements.append(totals_table)

    elements.append(
        Spacer(1, 20)
    )

    # ------------------------------------------------------
    # PAYMENT STATUS
    # ------------------------------------------------------

    status_text = invoice.get_status_display()

    elements.append(
        Table(
            [
                [
                    Paragraph(
                        '<b>Payment Status</b>',
                        styles['Normal']
                    ),
                    Paragraph(
                        f'<b>{status_text}</b>',
                        right_style
                    ),
                ]
            ],
            colWidths=[
                90 * mm,
                90 * mm
            ],
            style=TableStyle([
                (
                    'BACKGROUND',
                    (0, 0),
                    (-1, -1),
                    colors.HexColor('#F8F9FA')
                ),
                (
                    'BOX',
                    (0, 0),
                    (-1, -1),
                    0.7,
                    colors.HexColor('#D0D5DD')
                ),
                (
                    'PADDING',
                    (0, 0),
                    (-1, -1),
                    8
                ),
                (
                    'VALIGN',
                    (0, 0),
                    (-1, -1),
                    'MIDDLE'
                ),
            ])
        )
    )

    elements.append(
        Spacer(1, 20)
    )

    # ------------------------------------------------------
    # PAYMENT HISTORY
    # ------------------------------------------------------

    elements.append(
        Paragraph(
            'Payment History',
            section_style
        )
    )

    elements.append(
        Spacer(1, 8)
    )

    payment_data = [
        [
            'Date',
            'Amount',
            'Method',
            'Reference',
        ]
    ]

    for payment in invoice.payments.all().order_by(
        'payment_date',
        'created_at'
    ):

        payment_data.append([
            str(payment.payment_date),
            f'₹{payment.amount:.2f}',
            str(payment.payment_method),
            payment.transaction_reference or '-',
        ])

    if len(payment_data) == 1:

        payment_data.append([
            '-',
            '-',
            'No payments recorded',
            '-',
        ])

    payment_table = Table(
        payment_data,
        colWidths=[
            35 * mm,
            40 * mm,
            45 * mm,
            60 * mm,
        ]
    )

    payment_table.setStyle(
        TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ALIGN', (1, 1), (1, -1), 'RIGHT'),
            ('PADDING', (0, 0), (-1, -1), 6),
        ])
    )

    elements.append(payment_table)

    elements.append(
        Spacer(1, 20)
    )

    elements.append(
        Paragraph(
            'Thank you for your business.',
            styles['Normal']
        )
    )

    # ------------------------------------------------------
    # GENERATE PDF
    # ------------------------------------------------------

    document.build(
        elements,
        onFirstPage=invoice_pdf_footer,
        onLaterPages=invoice_pdf_footer,
    )

    pdf = buffer.getvalue()

    buffer.close()

    response = HttpResponse(
        pdf,
        content_type='application/pdf'
    )

    response['Content-Disposition'] = (
        f'attachment; '
        f'filename="{invoice.invoice_number}.pdf"'
    )

    return response
