
from io import BytesIO
import csv

from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from accounts.permissions import get_user_permissions, permission_required
from accounts.views import is_staff_user
from assignments.models import ProjectAssignment
from projects.models import Project
from reports.models import DailySiteReport


# ==================================================
# COMMON STAFF CONTEXT
# ==================================================

def get_reports_context(request, **kwargs):
    """
    Common context for all Reports module pages.
    Keeps the staff sidebar and topbar consistent.
    """

    context = {
        'permissions': get_user_permissions(request.user),
        'active_nav': 'reports',
        'dashboard_title': 'Project Reports',
        'is_admin': request.user.roles.filter(
            name='Admin'
        ).exists(),
    }

    context.update(kwargs)

    return context


# ==================================================
# PROJECT ACCESS
# ==================================================

def get_project_assignment(request, project_id):

    project = get_object_or_404(
        Project,
        id=project_id
    )

    is_admin = request.user.roles.filter(
        name='Admin'
    ).exists()

    if is_admin:
        return None, project

    assignment = get_object_or_404(
        ProjectAssignment,
        project=project,
        user=request.user,
        is_active=True
    )

    return assignment, project


# ==================================================
# REPORT FILTERS
# ==================================================

def get_filtered_reports(request, project):

    reports = project.daily_reports.all().order_by(
        '-report_date',
        '-id'
    )

    search = request.GET.get(
        'search',
        ''
    ).strip()

    date = request.GET.get(
        'date',
        ''
    ).strip()

    stage_id = request.GET.get(
        'stage',
        ''
    ).strip()

    weather = request.GET.get(
        'weather',
        ''
    ).strip()

    if search:
        reports = reports.filter(
            Q(work_completed__icontains=search)
            | Q(issues__icontains=search)
            | Q(remarks__icontains=search)
        )

    if date:
        reports = reports.filter(
            report_date=date
        )

    if stage_id:
        reports = reports.filter(
            stage_id=stage_id
        )

    if weather in dict(DailySiteReport.WEATHER_CHOICES):
        reports = reports.filter(
            weather=weather
        )

    return reports, {
        'search': search,
        'selected_date': date,
        'selected_stage': stage_id,
        'selected_weather': weather,
    }


# ==================================================
# REPORTS PROJECTS DASHBOARD
# ==================================================

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_reports')
def reports_projects_dashboard(request):

    active_projects = Project.objects.exclude(
        status='completed'
    )

    is_admin = request.user.roles.filter(
        name='Admin'
    ).exists()

    if is_admin:

        projects = active_projects

    else:

        assigned_project_ids = ProjectAssignment.objects.filter(
            user=request.user,
            is_active=True
        ).values_list(
            'project_id',
            flat=True
        )

        projects = active_projects.filter(
            id__in=assigned_project_ids
        )

    projects = projects.order_by(
        '-updated_at',
        '-id'
    )

    paginator = Paginator(
        projects,
        10
    )

    projects = paginator.get_page(
        request.GET.get('page')
    )

    context = get_reports_context(
        request,
        projects=projects,
        dashboard_title='Reports',
    )

    return render(
        request,
        'reports/projects_dashboard.html',
        context
    )


# ==================================================
# PROJECT REPORTS DASHBOARD
# ==================================================

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_reports')
def reports_dashboard(request, project_id):

    assignment, project = get_project_assignment(
        request,
        project_id
    )

    reports, filters = get_filtered_reports(
        request,
        project
    )

    stages = project.stages.all()

    context = get_reports_context(
        request,
        project=project,
        assignment=assignment,
        reports=reports,
        stages=stages,
        **filters,
    )

    return render(
        request,
        'reports/dashboard.html',
        context
    )


# ==================================================
# EXPORT REPORTS CSV
# ==================================================

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_reports')
def export_reports_csv(request, project_id):

    assignment, project = get_project_assignment(
        request,
        project_id
    )

    reports, filters = get_filtered_reports(
        request,
        project
    )

    response = HttpResponse(
        content_type='text/csv; charset=utf-8'
    )

    response['Content-Disposition'] = (
        f'attachment; filename="project_{project.id}_reports.csv"'
    )

    response.write('\ufeff')

    writer = csv.writer(response)

    writer.writerow([
        'Report Date',
        'Project',
        'Stage',
        'Work Completed',
        'Progress (%)',
        'Workers',
        'Weather',
        'Site Conditions',
        'Issues',
        'Remarks',
        'Submitted By',
    ])

    for report in reports:

        writer.writerow([
            report.report_date,
            project.name,
            report.stage if report.stage else '',
            report.work_completed,
            report.progress,
            report.workers_count,
            report.get_weather_display(),
            report.site_conditions,
            report.issues,
            report.remarks,
            report.submitted_by if report.submitted_by else '',
        ])

    return response


# ==================================================
# EXPORT REPORTS PDF
# ==================================================

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_reports')
def export_reports_pdf(request, project_id):

    assignment, project = get_project_assignment(
        request,
        project_id
    )

    reports, filters = get_filtered_reports(
        request,
        project
    )

    response = HttpResponse(
        content_type='application/pdf'
    )

    response['Content-Disposition'] = (
        f'attachment; filename="project_{project.id}_reports.pdf"'
    )

    pdf = SimpleDocTemplate(
        response,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'ReportTitle',
        parent=styles['Title'],
        alignment=TA_CENTER,
        textColor=colors.HexColor('#59634F'),
        spaceAfter=8,
    )

    section_style = ParagraphStyle(
        'ReportSection',
        parent=styles['Heading2'],
        textColor=colors.HexColor('#59634F'),
        spaceBefore=12,
        spaceAfter=6,
    )

    body_style = styles['BodyText']

    story = []

    story.append(
        Paragraph(
            'ArchitectPACE',
            title_style
        )
    )

    story.append(
        Paragraph(
            'Daily Site Reports',
            styles['Heading1']
        )
    )

    story.append(
        Paragraph(
            f'<b>Project:</b> {escape(str(project.name))}',
            body_style
        )
    )

    story.append(
        Paragraph(
            f'<b>Total Reports:</b> {reports.count()}',
            body_style
        )
    )

    story.append(
        Spacer(1, 12)
    )

    def safe_text(value):

        text = str(value) if value not in (None, '') else '-'

        return escape(text).replace(
            '\n',
            '<br/>'
        )

    for report in reports:

        story.append(
            Paragraph(
                f'Report: {report.report_date.strftime("%d %b %Y")}',
                section_style
            )
        )

        rows = [
            ['Field', 'Details'],
            ['Project Stage', safe_text(report.stage)],
            ['Work Completed', safe_text(report.work_completed)],
            ['Progress', f'{report.progress}%'],
            ['Workers', str(report.workers_count)],
            ['Weather', safe_text(report.get_weather_display())],
            ['Site Conditions', safe_text(report.site_conditions)],
            ['Issues', safe_text(report.issues)],
            ['Remarks', safe_text(report.remarks)],
            ['Submitted By', safe_text(report.submitted_by)],
        ]

        table_data = [
            [
                Paragraph(
                    safe_text(row[0]),
                    body_style
                ),
                Paragraph(
                    row[1],
                    body_style
                ),
            ]
            for row in rows
        ]

        table = Table(
            table_data,
            colWidths=[
                42 * mm,
                132 * mm
            ],
            repeatRows=1,
        )

        table.setStyle(
            TableStyle([
                (
                    'BACKGROUND',
                    (0, 0),
                    (-1, 0),
                    colors.HexColor('#59634F')
                ),
                (
                    'TEXTCOLOR',
                    (0, 0),
                    (-1, 0),
                    colors.white
                ),
                (
                    'FONTNAME',
                    (0, 0),
                    (-1, 0),
                    'Helvetica-Bold'
                ),
                (
                    'BACKGROUND',
                    (0, 1),
                    (0, -1),
                    colors.HexColor('#EEF1E9')
                ),
                (
                    'GRID',
                    (0, 0),
                    (-1, -1),
                    0.5,
                    colors.lightgrey
                ),
                (
                    'VALIGN',
                    (0, 0),
                    (-1, -1),
                    'TOP'
                ),
                (
                    'LEFTPADDING',
                    (0, 0),
                    (-1, -1),
                    7
                ),
                (
                    'RIGHTPADDING',
                    (0, 0),
                    (-1, -1),
                    7
                ),
                (
                    'TOPPADDING',
                    (0, 0),
                    (-1, -1),
                    6
                ),
                (
                    'BOTTOMPADDING',
                    (0, 0),
                    (-1, -1),
                    6
                ),
            ])
        )

        story.append(table)
        story.append(Spacer(1, 12))

    if not reports.exists():

        story.append(
            Paragraph(
                'No daily site reports match the selected filters.',
                body_style
            )
        )

    pdf.build(story)

    return response


# ==================================================
# CREATE DAILY REPORT
# ==================================================

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_reports')
def create_daily_report(request, project_id):

    assignment, project = get_project_assignment(
        request,
        project_id
    )

    stages = project.stages.all()

    def render_create(errors=None):

        context = get_reports_context(
            request,
            project=project,
            assignment=assignment,
            stages=stages,
            weather_choices=DailySiteReport.WEATHER_CHOICES,
            errors=errors or {},
            dashboard_title='Create Daily Report',
        )

        return render(
            request,
            'reports/create_report.html',
            context
        )

    if request.method == 'POST':

        report_date = request.POST.get(
            'report_date',
            ''
        ).strip()

        if not report_date:

            return render_create({
                'report_date': [
                    'Please select a report date.'
                ]
            })

        stage_id = request.POST.get(
            'stage',
            ''
        )

        work_completed = request.POST.get(
            'work_completed',
            ''
        ).strip()

        try:

            progress = int(
                request.POST.get('progress', 0)
            )

            workers_count = int(
                request.POST.get('workers_count', 0)
            )

        except (ValueError, TypeError):

            return render_create({
                'progress': [
                    'Progress and worker count must be valid whole numbers.'
                ]
            })

        weather = request.POST.get(
            'weather',
            'sunny'
        )

        site_conditions = request.POST.get(
            'site_conditions',
            ''
        ).strip()

        issues = request.POST.get(
            'issues',
            ''
        ).strip()

        remarks = request.POST.get(
            'remarks',
            ''
        ).strip()

        stage = None

        if stage_id:

            stage = get_object_or_404(
                project.stages,
                pk=stage_id
            )

        report = DailySiteReport(
            project=project,
            stage=stage,
            report_date=report_date,
            work_completed=work_completed,
            progress=progress,
            workers_count=workers_count,
            weather=weather,
            site_conditions=site_conditions,
            issues=issues,
            remarks=remarks,
            submitted_by=request.user,
        )

        try:

            report.full_clean()
            report.save()

        except ValidationError as error:

            return render_create(
                getattr(
                    error,
                    'message_dict',
                    {'__all__': error.messages}
                )
            )

        return redirect(
            'reports:reports_dashboard',
            project_id=project.id
        )

    return render_create()


# ==================================================
# REPORT DETAIL
# ==================================================

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_reports')
def report_detail(request, project_id, report_id):

    assignment, project = get_project_assignment(
        request,
        project_id
    )

    report = get_object_or_404(
        DailySiteReport,
        id=report_id,
        project=project
    )

    context = get_reports_context(
        request,
        project=project,
        assignment=assignment,
        report=report,
        dashboard_title='Report Details',
    )

    return render(
        request,
        'reports/report_detail.html',
        context
    )


# ==================================================
# EDIT DAILY REPORT
# ==================================================

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_reports')
def edit_daily_report(request, project_id, report_id):

    assignment, project = get_project_assignment(
        request,
        project_id
    )

    report = get_object_or_404(
        DailySiteReport,
        id=report_id,
        project=project
    )

    stages = project.stages.all()

    def render_edit(errors=None):

        context = get_reports_context(
            request,
            project=project,
            assignment=assignment,
            report=report,
            stages=stages,
            weather_choices=DailySiteReport.WEATHER_CHOICES,
            errors=errors or {},
            dashboard_title='Edit Daily Report',
        )

        return render(
            request,
            'reports/edit_report.html',
            context
        )

    if request.method == 'POST':

        report_date = request.POST.get(
            'report_date',
            ''
        ).strip()

        if not report_date:

            return render_edit({
                'report_date': [
                    'Please select a report date.'
                ]
            })

        stage_id = request.POST.get(
            'stage',
            ''
        )

        work_completed = request.POST.get(
            'work_completed',
            ''
        ).strip()

        try:

            progress = int(
                request.POST.get('progress', 0)
            )

            workers_count = int(
                request.POST.get('workers_count', 0)
            )

        except (ValueError, TypeError):

            return render_edit({
                'progress': [
                    'Progress and worker count must be valid whole numbers.'
                ]
            })

        weather = request.POST.get(
            'weather',
            'sunny'
        )

        site_conditions = request.POST.get(
            'site_conditions',
            ''
        ).strip()

        issues = request.POST.get(
            'issues',
            ''
        ).strip()

        remarks = request.POST.get(
            'remarks',
            ''
        ).strip()

        stage = None

        if stage_id:

            stage = get_object_or_404(
                project.stages,
                pk=stage_id
            )

        report.report_date = report_date
        report.stage = stage
        report.work_completed = work_completed
        report.progress = progress
        report.workers_count = workers_count
        report.weather = weather
        report.site_conditions = site_conditions
        report.issues = issues
        report.remarks = remarks

        try:

            report.full_clean()
            report.save()

        except ValidationError as error:

            return render_edit(
                getattr(
                    error,
                    'message_dict',
                    {'__all__': error.messages}
                )
            )

        return redirect(
            'reports:report_detail',
            project_id=project.id,
            report_id=report.id
        )

    return render_edit()


# ==================================================
# DELETE DAILY REPORT
# ==================================================

@login_required(login_url='/staff/')
@user_passes_test(is_staff_user, login_url='/staff/')
@permission_required('manage_reports')
def delete_daily_report(request, project_id, report_id):

    assignment, project = get_project_assignment(
        request,
        project_id
    )

    report = get_object_or_404(
        DailySiteReport,
        id=report_id,
        project=project
    )

    if request.method == 'POST':

        report.delete()

        return redirect(
            'reports:reports_dashboard',
            project_id=project.id
        )

    context = get_reports_context(
        request,
        project=project,
        assignment=assignment,
        report=report,
        dashboard_title='Delete Daily Report',
    )

    return render(
        request,
        'reports/delete_report.html',
        context
    )
