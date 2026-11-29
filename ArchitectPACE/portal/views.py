import os
from decimal import Decimal
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Avg
from django.shortcuts import redirect, render, get_object_or_404
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie, csrf_protect
from functools import wraps
from projects.models import Project
from media.models import Media
from documents.models import Document
from billing.models import Invoice
from stages.models import ProgressUpdate
from communication.models import Message, MessageRead
from notifications.models import Notification
from django.contrib.auth.forms import SetPasswordForm
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from django.views.decorators.http import require_http_methods
from clients.models import Client, ClientPasswordResetRequest
from project_overview.models import ProjectOverview
from project_overview.forms import DETAIL_FORMS
from django.core.paginator import Paginator
from django.db.models import Q

User = get_user_model()

# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------



# --------------------------------------------------
# CLIENT ACCESS VALIDATION
# --------------------------------------------------

def client_access_required(view_func):

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        try:
            client = request.user.client_profile

        except Client.DoesNotExist:

            return render(
                request,
                'portal/access_denied.html',
                status=403
            )

        # Check client and user account status.
        if (
            not request.user.is_active
            or not client.is_active
            or client.access_status != 'approved'
        ):

            logout(request)

            messages.error(
                request,
                'Your portal access is unavailable. '
                'Please contact the administrator.'
            )

            return redirect('client_login')

        return view_func(
            request,
            *args,
            **kwargs
        )

    return wrapper




def get_client_active_projects(client):
    """
    Return only projects that are not completed.

    Completed projects remain available through
    the existing Project History page.
    """
    return client.projects.exclude(
        status='completed'
    )


def get_client_active_project_or_none(client, project_id):
    """
    Allow access only to projects belonging to this client
    that are not completed.
    """
    return Project.objects.filter(
        id=project_id,
        client=client
    ).exclude(
        status='completed'
    ).first()




def attach_client_project_overview(project):
    """
    Attach only client-visible Structure Overview information
    and client-visible drawings/models to a project.
    """

    overview = ProjectOverview.objects.filter(
        project=project,
        client_visible=True
    ).first()

    # Default values when no client-visible overview exists.
    project.client_overview = overview
    project.client_overview_detail = None
    project.client_drawings = Document.objects.none()
    project.client_drawings_2d = Media.objects.none()
    project.client_models_3d = Media.objects.none()

    if not overview:
        return

    # Get project-type-specific details.
    detail_form_class = DETAIL_FORMS.get(
        overview.project_type
    )

    if detail_form_class:
        detail_model = detail_form_class._meta.model

        project.client_overview_detail = detail_model.objects.filter(
            overview=overview
        ).first()

    # Client-visible 2D drawings from Documents.
    project.client_drawings = Document.objects.filter(
        project=project,
        client_visible=True,
        document_type__in=[
            'drawing',
            'floor_plan',
            'elevation',
        ]
    ).select_related(
        'stage',
        'task',
        'uploaded_by'
    ).order_by(
        '-created_at'
    )

    # Client-visible 2D drawings from Media.
    project.client_drawings_2d = Media.objects.filter(
        project=project,
        client_visible=True,
        media_type='2d_drawing'
    ).select_related(
        'stage',
        'task',
        'daily_report',
        'uploaded_by'
    ).order_by(
        '-created_at'
    )

    # Client-visible 3D models.
    project.client_models_3d = Media.objects.filter(
        project=project,
        client_visible=True,
        media_type='3d_model'
    ).select_related(
        'stage',
        'task',
        'daily_report',
        'uploaded_by'
    ).order_by(
        '-created_at'
    )

# --------------------------------------------------
# CLIENT LOGIN
# --------------------------------------------------

# --------------------------------------------------
# CLIENT LOGIN
# --------------------------------------------------

@ensure_csrf_cookie
@csrf_protect
def client_login(request):

    # Already authenticated user.
    if request.user.is_authenticated:

        try:
            client = request.user.client_profile

            if (
                client.is_active
                and client.access_status == 'approved'
                and request.user.is_active
            ):
                return redirect('client_dashboard')

            logout(request)

            if client.access_status == 'pending':
                messages.warning(
                    request,
                    'Your account is waiting for admin approval.'
                )

            else:
                messages.error(
                    request,
                    'Your client access has been revoked or disabled.'
                )

        except Client.DoesNotExist:
            logout(request)

    # Process login form.
    if request.method == 'POST':

        email = request.POST.get(
            'email',
            ''
        ).strip().lower()

        password = request.POST.get(
            'password',
            ''
        )

        # Find account using email.
        user_obj = User.objects.filter(
            email__iexact=email
        ).first()

        user = None

        if user_obj:
            user = authenticate(
                request,
                username=user_obj.username,
                password=password
            )

        if user is None:

            messages.error(
                request,
                'Invalid email or password.'
            )

            return render(
                request,
                'portal/client_login.html'
            )

        # Verify client account.
        try:
            client = user.client_profile

        except Client.DoesNotExist:

            messages.error(
                request,
                'Invalid email or password.'
            )

            return render(
                request,
                'portal/client_login.html'
            )

        # Check user account status.
        if not user.is_active or not client.is_active:

            messages.error(
                request,
                'Your account is disabled. Please contact the administrator.'
            )

            return render(
                request,
                'portal/client_login.html'
            )

        # Check admin approval.
        if client.access_status == 'pending':

            messages.warning(
                request,
                'Your account is awaiting admin approval. '
                'Please try again after approval.'
            )

            return render(
                request,
                'portal/client_login.html'
            )

        if client.access_status == 'revoked':

            messages.error(
                request,
                'Your client access has been revoked. '
                'Please contact the administrator.'
            )

            return render(
                request,
                'portal/client_login.html'
            )

        # Only approved clients can log in.
        if client.access_status != 'approved':

            messages.error(
                request,
                'Your account is not approved for portal access.'
            )

            return render(
                request,
                'portal/client_login.html'
            )

        # Successful login.
        login(request, user)

        messages.success(
            request,
            'Welcome to ArchitectPACE Client Portal.'
        )

        return redirect('client_dashboard')

    return render(
        request,
        'portal/client_login.html'
    )


# --------------------------------------------------
# CLIENT LOGOUT
# --------------------------------------------------

@login_required(login_url='/portal/')
def client_logout(request):

    logout(request)

    return redirect('client_login')


# --------------------------------------------------
# CLIENT DASHBOARD
# --------------------------------------------------

@login_required(login_url='/portal/')
@client_access_required
def client_dashboard(request):

    try:
        client = request.user.client_profile

    except Client.DoesNotExist:

        return render(
            request,
            'portal/access_denied.html',
            status=403
        )

    # Only non-completed projects appear on dashboard.

# Only non-completed projects appear on dashboard.
    projects = get_client_active_projects(client)

    for project in projects:

        # Attach client-visible Structure Overview.
        attach_client_project_overview(project)

        project.unread_message_count = MessageRead.objects.filter(
            message__project=project,
            user=request.user,
            is_read=False
        ).count()


    # Count all projects assigned to this client.
    total_projects = client.projects.count()

    # Count active projects displayed on the dashboard.
    active_projects_count = projects.count()

    # Count ongoing projects.
    ongoing_projects = projects.filter(
        status='ongoing'
    ).count()

    # Count completed projects.
    completed_projects = client.projects.filter(
        status='completed'
    ).count()

    # Client notifications.
    notifications = Notification.objects.filter(
        recipient=request.user
    )

    unread_notification_count = notifications.filter(
        is_read=False
    ).count()

    recent_notifications = notifications[:5]

    # Only invoices belonging to active projects.
    invoices = Invoice.objects.filter(
        client=client,
        project__in=projects
    ).exclude(
        status='cancelled'
    )

    # Financial summary.
    total_invoiced = (
        invoices.aggregate(
            total=Sum('total_amount')
        )['total']
        or Decimal('0.00')
    )

    total_paid = (
        invoices.aggregate(
            total=Sum('amount_paid')
        )['total']
        or Decimal('0.00')
    )

    total_balance = (
        invoices.aggregate(
            total=Sum('balance_due')
        )['total']
        or Decimal('0.00')
    )

    unpaid_invoice_count = invoices.filter(
        balance_due__gt=0
    ).count()

    # Average progress of active projects only.
    average_progress = (
        projects.aggregate(
            avg=Avg('progress')
        )['avg']
        or 0
    )

    context = {
        'client': client,
        'projects': projects,
        'total_projects': total_projects,
        'active_projects_count': active_projects_count,
        'ongoing_projects': ongoing_projects,
        'completed_projects': completed_projects,
        'notifications': recent_notifications,
        'unread_notification_count': unread_notification_count,
        'active_nav': 'dashboard',

        'primary_project_id': (
            projects.first().id if projects.exists() else None
        ),

        'total_invoiced': total_invoiced,
        'total_paid': total_paid,
        'total_balance': total_balance,
        'unpaid_invoice_count': unpaid_invoice_count,
        'average_progress': round(average_progress),
    }

    return render(
        request,
        'portal/client_dashboard.html',
        context
    )





@login_required
def client_projects(request):
    client = request.user.client_profile

    # Only the client's current (non-completed) projects
    projects = client.projects.exclude(
        status='completed'
    ).order_by('-id')

    # Search
    search_query = request.GET.get('q', '').strip()

    if search_query:
        projects = projects.filter(
            Q(name__icontains=search_query) |
            Q(project_code__icontains=search_query) |
            Q(location__icontains=search_query)
        )

    # Pagination: 5 projects per page
    paginator = Paginator(projects, 5)

    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'projects': page_obj,
        'page_obj': page_obj,
        'search_query': search_query,
        'active_nav': 'projects',
        'dashboard_title': 'My Projects',
    }

    return render(
        request,
        'portal/client_projects.html',
        context
    )
# --------------------------------------------------
# CLIENT PROFILE
# --------------------------------------------------

@login_required(login_url='/portal/')
@client_access_required
def client_profile(request):

    try:
        client = request.user.client_profile

    except Client.DoesNotExist:

        return render(
            request,
            'portal/access_denied.html',
            status=403
        )

    context = {
        'client': client,
        'profile_user': request.user,
    }

    return render(
        request,
        'portal/client_profile.html',
        context
    )


# --------------------------------------------------
# CLIENT PROJECT DETAIL
# --------------------------------------------------


@login_required(login_url='/portal/')
@client_access_required
def project_detail(request, project_id):

    # Client profile
    try:
        client = request.user.client_profile
    except Client.DoesNotExist:
        return render(
            request,
            'portal/access_denied.html',
            status=403
        )

    # Only this client's active project
    project = get_client_active_project_or_none(
        client,
        project_id
    )

    if project is None:
        return render(
            request,
            'portal/access_denied.html',
            status=403
        )

    # --------------------------------------------------
    # CLIENT-VISIBLE STAGES
    # --------------------------------------------------

    stages = project.stages.filter(
        client_visible=True
    ).order_by('order')

    total_stages = stages.count()

    completed_stages = stages.filter(
        status='completed'
    ).count()

    remaining_stages = total_stages - completed_stages

    stage_completion_percentage = (
        round((completed_stages / total_stages) * 100)
        if total_stages else 0
    )

    stage_progress_average = (
        stages.aggregate(
            avg=Avg('progress')
        )['avg'] or 0
    )

    # --------------------------------------------------
    # CLIENT-VISIBLE PROGRESS UPDATES
    # --------------------------------------------------

    progress_updates = ProgressUpdate.objects.filter(
        stage__project=project,
        stage__client_visible=True
    ).select_related(
        'stage',
        'updated_by'
    ).order_by(
        '-update_date',
        '-created_at'
    )

    # --------------------------------------------------
    # CLIENT-VISIBLE MEDIA
    # --------------------------------------------------

    media = Media.objects.filter(
        project=project,
        client_visible=True
    ).select_related(
        'stage',
        'task',
        'daily_report',
        'uploaded_by'
    ).order_by(
        '-created_at'
    )

    drawings_2d = media.filter(
        media_type='2d_drawing'
    )

    models_3d = media.filter(
        media_type='3d_model'
    )

    site_media = media.filter(
        media_type__in=[
            'photo',
            'video',
            '3d_image',
        ]
    )

    # --------------------------------------------------
    # CLIENT-VISIBLE DOCUMENTS
    # --------------------------------------------------

    documents = Document.objects.filter(
        project=project,
        client_visible=True
    ).select_related(
        'stage',
        'task'
    ).order_by(
        '-created_at'
    )

    # --------------------------------------------------
    # CLIENT FINANCIAL INSIGHTS
    # Only this client's invoices for this project.
    # Cancelled invoices are excluded.
    # --------------------------------------------------

    invoices = Invoice.objects.filter(
        project=project,
        client=client
    ).exclude(
        status='cancelled'
    ).prefetch_related(
        'payments'
    ).order_by(
        '-invoice_date'
    )

    invoice_summary = invoices.aggregate(
        total_invoiced=Sum('total_amount'),
        total_paid=Sum('amount_paid'),
        total_balance=Sum('balance_due'),
    )

    total_invoiced = (
        invoice_summary['total_invoiced']
        or Decimal('0.00')
    )

    total_paid = (
        invoice_summary['total_paid']
        or Decimal('0.00')
    )

    total_balance = (
        invoice_summary['total_balance']
        or Decimal('0.00')
    )

    unpaid_invoice_count = invoices.filter(
        balance_due__gt=0
    ).count()

    paid_invoice_count = invoices.filter(
        balance_due=0
    ).count()

    total_invoice_count = invoices.count()

    # --------------------------------------------------
    # CONTEXT
    # --------------------------------------------------

    context = {
        'client': client,
        'project': project,

        # Project insights
        'stages': stages,
        'total_stages': total_stages,
        'completed_stages': completed_stages,
        'remaining_stages': remaining_stages,
        'stage_completion_percentage': stage_completion_percentage,
        'stage_progress_average': round(stage_progress_average),

        # Progress updates
        'progress_updates': progress_updates,

        # Architectural workspace
        'drawings_2d': drawings_2d,
        'models_3d': models_3d,

        # Media gallery
        'media': media,
        'site_media': site_media,

        # Documents
        'documents': documents,

        # Client financial insights
        'invoices': invoices,
        'total_invoiced': total_invoiced,
        'total_paid': total_paid,
        'total_balance': total_balance,
        'unpaid_invoice_count': unpaid_invoice_count,
        'paid_invoice_count': paid_invoice_count,
        'total_invoice_count': total_invoice_count,
    }

    return render(
        request,
        'portal/project_detail.html',
        context
    )

# --------------------------------------------------
# CLIENT PROJECT MEDIA GALLERY
# --------------------------------------------------

# --------------------------------------------------
# CLIENT PROJECT MEDIA GALLERY
# --------------------------------------------------

@login_required(login_url='/portal/')
@client_access_required
def client_project_media_gallery(request, project_id):

    # Verify client profile.
    try:
        client = request.user.client_profile

    except Client.DoesNotExist:
        return render(
            request,
            'portal/access_denied.html',
            status=403
        )

    # Verify project ownership and active status.
    project = get_client_active_project_or_none(
        client,
        project_id
    )

    if project is None:
        return render(
            request,
            'portal/access_denied.html',
            status=403
        )

    # Base queryset: client-visible media only.
    media_items = Media.objects.filter(
        project=project,
        client_visible=True,
        media_type__in=[
            'photo',
            'video',
            '3d_image',
        ]
    ).select_related(
        'stage',
        'task',
        'daily_report',
        'uploaded_by'
    ).order_by(
        '-created_at'
    )

    # Media counts.
    photo_count = media_items.filter(
        media_type='photo'
    ).count()

    video_count = media_items.filter(
        media_type='video'
    ).count()

    image_3d_count = media_items.filter(
        media_type='3d_image'
    ).count()

    total_media_count = media_items.count()

    # Category filter.
    selected_type = request.GET.get(
        'type',
        'all'
    )

    valid_types = [
        'all',
        'photo',
        'video',
        '3d_image',
    ]

    if selected_type not in valid_types:
        selected_type = 'all'

    if selected_type != 'all':
        media_items = media_items.filter(
            media_type=selected_type
        )

    # Pagination: 5 items per page.
    paginator = Paginator(
        media_items,
        5
    )

    page_obj = paginator.get_page(
        request.GET.get('page')
    )

    # Selected media.
    selected_media_id = request.GET.get('media')

    selected_media = None

    if selected_media_id:
        selected_media = next(
            (
                item for item in page_obj.object_list
                if str(item.id) == selected_media_id
            ),
            None
        )

    # Default selection.
    if selected_media is None:
        selected_media = (
            page_obj.object_list[0]
            if page_obj.object_list
            else None
        )

    context = {
        'client': client,
        'project': project,

        'media_items': page_obj,
        'page_obj': page_obj,
        'selected_media': selected_media,

        'total_media_count': total_media_count,
        'photo_count': photo_count,
        'video_count': video_count,
        'image_3d_count': image_3d_count,

        'selected_type': selected_type,

        'active_nav': 'media',
        'dashboard_title': 'Project Media Gallery',
    }

    return render(
        request,
        'portal/project_media_gallery.html',
        context
    )


# --------------------------------------------------
# CLIENT PROJECT MESSAGES
# --------------------------------------------------

@login_required(login_url='/portal/')
@client_access_required
def client_project_messages(request, project_id):

    # Verify client.
    try:
        client = request.user.client_profile

    except Client.DoesNotExist:
        return render(
            request,
            'portal/access_denied.html',
            status=403
        )

    # Verify access to the requested active project.
    project = get_client_active_project_or_none(
        client,
        project_id
    )

    if project is None:
        return render(
            request,
            'portal/access_denied.html',
            status=403
        )

    # --------------------------------------------------
    # OTHER PROJECTS AVAILABLE TO THIS CLIENT
    # --------------------------------------------------

    other_projects = get_client_active_projects(
        client
    ).exclude(
        id=project.id
    ).order_by(
        'name'
    )

    # --------------------------------------------------
    # SEND MESSAGE
    # --------------------------------------------------

    if request.method == 'POST':

        message_text = request.POST.get(
            'message',
            ''
        ).strip()

        attachment = request.FILES.get('attachment')

        if not message_text and not attachment:

            messages.error(
                request,
                'Please enter a message or attach a file.'
            )

        elif len(message_text) > 2000:

            messages.error(
                request,
                'Messages cannot exceed 2000 characters.'
            )

        else:

            if attachment:

                allowed_extensions = {
                    '.pdf',
                    '.jpg',
                    '.jpeg',
                    '.png',
                    '.doc',
                    '.docx',
                    '.xls',
                    '.xlsx',
                }

                file_extension = os.path.splitext(
                    attachment.name
                )[1].lower()

                if file_extension not in allowed_extensions:

                    messages.error(
                        request,
                        'Unsupported file type. Upload PDF, image, '
                        'Word, or Excel files only.'
                    )

                    return redirect(
                        'client_project_messages',
                        project_id=project.id
                    )

                max_file_size = 10 * 1024 * 1024

                if attachment.size > max_file_size:

                    messages.error(
                        request,
                        'Attachment size cannot exceed 10 MB.'
                    )

                    return redirect(
                        'client_project_messages',
                        project_id=project.id
                    )

            Message.objects.create(
                project=project,
                sender=request.user,
                message=message_text,
                attachment=attachment
            )

            messages.success(
                request,
                'Message sent successfully.'
            )

            return redirect(
                'client_project_messages',
                project_id=project.id
            )

    # --------------------------------------------------
    # MARK MESSAGES AS READ
    # --------------------------------------------------

    MessageRead.objects.filter(
        message__project=project,
        user=request.user,
        is_read=False
    ).update(
        is_read=True,
        read_at=timezone.now()
    )

    # --------------------------------------------------
    # DISPLAY MESSAGES
    # --------------------------------------------------

    project_messages = Message.objects.filter(
        project=project,
        is_active=True
    ).select_related(
        'sender'
    ).order_by(
        'sent_at'
    )

    # --------------------------------------------------
    # CONTEXT
    # --------------------------------------------------

    context = {
        'client': client,
        'project': project,
        'project_messages': project_messages,
        'other_projects': other_projects,
        'active_nav': 'messages',
    }

    return render(
        request,
        'portal/project_messages.html',
        context
    )

# --------------------------------------------------
# MARK CLIENT NOTIFICATION AS READ
# --------------------------------------------------

@login_required(login_url='/portal/')
@client_access_required
def mark_client_notification_read(request, notification_id):

    notification = Notification.objects.filter(
        id=notification_id,
        recipient=request.user
    ).first()

    if notification is None:

        return render(
            request,
            'portal/access_denied.html',
            status=403
        )

    notification.is_read = True

    notification.save(
        update_fields=['is_read']
    )

    return redirect('client_dashboard')


# --------------------------------------------------
# CLIENT INVOICES
# --------------------------------------------------
@login_required(login_url='/portal/')
@client_access_required
def client_invoices(request):

    try:
        client = request.user.client_profile

    except Client.DoesNotExist:

        return render(
            request,
            'portal/access_denied.html',
            status=403
        )

    # Only active projects appear in the invoice section.
    projects = get_client_active_projects(client)

    # Only invoices belonging to active projects.
    invoices = Invoice.objects.filter(
        client=client,
        project__in=projects
    ).select_related(
        'project'
    ).prefetch_related(
        'payments'
    ).order_by(
        '-invoice_date'
    )

    # Optional project filter.
    selected_project_id = request.GET.get('project')

    if selected_project_id:

        invoices = invoices.filter(
            project_id=selected_project_id
        )

    # Optional invoice status filter.
    selected_status = request.GET.get('status')

    valid_statuses = [
        choice[0] for choice in Invoice.STATUS_CHOICES
    ]

    if selected_status in valid_statuses:

        invoices = invoices.filter(
            status=selected_status
        )

    else:
        selected_status = ''

    summary_invoices = Invoice.objects.filter(
        client=client,
        project__in=projects
    ).exclude(
        status='cancelled'
    )

    total_invoiced = (
        summary_invoices.aggregate(
            total=Sum('total_amount')
        )['total']
        or Decimal('0.00')
    )

    total_paid = (
        summary_invoices.aggregate(
            total=Sum('amount_paid')
        )['total']
        or Decimal('0.00')
    )

    total_balance = (
        summary_invoices.aggregate(
            total=Sum('balance_due')
        )['total']
        or Decimal('0.00')
    )

    unpaid_invoice_count = summary_invoices.filter(
        balance_due__gt=0
    ).count()

    context = {
        'client': client,
        'projects': projects,
        'invoices': invoices,
        'selected_project_id': selected_project_id or '',
        'selected_status': selected_status,
        'status_choices': Invoice.STATUS_CHOICES,
        'total_invoiced': total_invoiced,
        'total_paid': total_paid,
        'total_balance': total_balance,
        'unpaid_invoice_count': unpaid_invoice_count,
        'active_nav': 'invoices',
    }

    return render(
        request,
        'portal/client_invoices.html',
        context
    )


# --------------------------------------------------
# CLIENT PROJECT HISTORY
# --------------------------------------------------

@login_required(login_url='/portal/')
@client_access_required
def client_project_history(request):

    try:
        client = request.user.client_profile

    except Client.DoesNotExist:

        return render(
            request,
            'portal/access_denied.html',
            status=403
        )

    # IMPORTANT:
    # Keep all client projects here, including completed projects.
    # This is the existing Project History section.
    projects = client.projects.filter(
        status='completed'
    ).order_by('name')

    selected_project_id = request.GET.get('project')

    selected_project = None

    history_updates = ProgressUpdate.objects.none()

    stages = []

    if selected_project_id:

        selected_project = projects.filter(
            id=selected_project_id
        ).first()

    # Show historical progress for the selected project.
    if selected_project:

        stages = selected_project.stages.filter(
            client_visible=True
        ).order_by(
            'order'
        )

        history_updates = ProgressUpdate.objects.filter(
            stage__project=selected_project,
            stage__client_visible=True
        ).select_related(
            'stage',
            'updated_by'
        ).order_by(
            '-update_date',
            '-created_at'
        )

    context = {
        'client': client,
        'projects': projects,
        'selected_project': selected_project,

        'selected_project_id': (
            str(selected_project.id)
            if selected_project else ''
        ),

        'stages': stages,
        'history_updates': history_updates,
        'active_nav': 'history',
    }

    return render(
        request,
        'portal/client_project_history.html',
        context
    )



@login_required(login_url='/portal/')
@client_access_required
def client_project_history_detail(request, project_id):

    try:
        client = request.user.client_profile

    except Client.DoesNotExist:
        return render(
            request,
            'portal/access_denied.html',
            status=403
        )

    project = get_object_or_404(
        client.projects.filter(status='completed'),
        id=project_id
    )

    stages = project.stages.filter(
        client_visible=True
    ).order_by('order')

    history_updates = ProgressUpdate.objects.filter(
        stage__project=project,
        stage__client_visible=True
    ).select_related(
        'stage',
        'updated_by'
    ).order_by(
        '-update_date',
        '-created_at'
    )

    context = {
        'client': client,
        'project': project,
        'stages': stages,
        'history_updates': history_updates,
        'active_nav': 'history',
    }

    return render(
        request,
        'portal/client_project_history_detail.html',
        context
    )


# --------------------------------------------------
# CLIENT FORGOT PASSWORD REQUEST
# --------------------------------------------------

@ensure_csrf_cookie
@csrf_protect
@require_http_methods(["GET", "POST"])
def client_password_reset_request(request):

    if request.method == 'POST':

        email = request.POST.get('email', '').strip().lower()

        user = User.objects.filter(
            email__iexact=email
        ).first()

        if user:

            try:
                client = user.client_profile

                if (
                    user.is_active
                    and client.is_active
                    and client.access_status == 'approved'
                ):

                    # Avoid creating duplicate pending requests.
                    pending_exists = ClientPasswordResetRequest.objects.filter(
                        client=client,
                        status='pending'
                    ).exists()

                    if not pending_exists:
                        ClientPasswordResetRequest.objects.create(
                            client=client
                        )

            except Client.DoesNotExist:
                pass

        # Always show the same message to prevent email enumeration.
        messages.success(
            request,
            'If an eligible client account exists for that email, '
            'a password reset request has been submitted for admin approval.'
        )

        return redirect('client_password_reset_request')

    return render(
        request,
        'portal/client_password_reset_request.html'
    )


# --------------------------------------------------
# CLIENT PASSWORD RESET CONFIRMATION
# --------------------------------------------------

@ensure_csrf_cookie
@csrf_protect
@require_http_methods(["GET", "POST"])
def client_password_reset_confirm(request, uidb64, token):

    user = None

    # Decode user ID from the reset URL
    try:
        user_id = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=user_id)

    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    # Validate the reset token
    if user is None or not default_token_generator.check_token(user, token):
        return render(
            request,
            'portal/client_password_reset_invalid.html',
            status=400
        )

    # Get client profile
    try:
        client = user.client_profile

    except Client.DoesNotExist:
        return render(
            request,
            'portal/client_password_reset_invalid.html',
            status=400
        )

    # Find the latest admin-approved reset request
    reset_request = ClientPasswordResetRequest.objects.filter(
        client=client,
        status='approved',
        email_sent_at__isnull=False
    ).order_by('-email_sent_at').first()

    # Check account access and reset request validity
    if (
        not user.is_active
        or not client.is_active
        or client.access_status != 'approved'
        or reset_request is None
    ):
        return render(
            request,
            'portal/client_password_reset_invalid.html',
            status=400
        )

    # Handle new password submission
    if request.method == 'POST':

        form = SetPasswordForm(user, request.POST)

        if form.is_valid():

            form.save()

            # Mark reset request as used
            reset_request.status = 'used'
            reset_request.save(update_fields=['status'])

            return redirect('client_password_reset_complete')

    else:
        form = SetPasswordForm(user)

    return render(
        request,
        'portal/client_password_reset_confirm.html',
        {'form': form}
    )


# --------------------------------------------------
# CLIENT PASSWORD RESET COMPLETE
# --------------------------------------------------

@require_http_methods(["GET"])
def client_password_reset_complete(request):

    return render(
        request,
        'portal/client_password_reset_complete.html'
    )
