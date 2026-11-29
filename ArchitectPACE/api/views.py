import os
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from identity.models import User
from .serializers import ( UserProfileSerializer, UserRolesPermissionsSerializer,)
from .serializers import UserProfileSerializer
from projects.models import Project
from assignments.models import ProjectAssignment
from accounts.permissions import get_user_permissions
from .serializers import ProjectSerializer
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import NotFound
from django.core.paginator import Paginator
from rest_framework import status
from django.db import models
from stages.models import ProjectStage
from .serializers import ProjectStageSerializer
from stages.models import ProjectStage, ProgressUpdate
from .serializers import (ProjectStageSerializer, ProgressUpdateSerializer,)
from tasks.models import Task , TaskProgressUpdate
from .serializers import TaskSerializer , TaskProgressUpdateSerializer
from documents.models import Document
from .serializers import DocumentSerializer
from rest_framework.parsers import MultiPartParser, FormParser
from django.http import FileResponse
from media.models import Media
from .serializers import MediaSerializer
from django.db.models import Q
from django.core.exceptions import ValidationError
from django.utils.text import get_valid_filename
from django.http import FileResponse
import mimetypes
from communication.models import Message, MessageRead, ProjectChatAccess
from .serializers import MessageSerializer
from django.core.files.uploadedfile import UploadedFile
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from accounts.views import is_staff_user
from django.http import FileResponse
from django.core.exceptions import ObjectDoesNotExist
from .serializers import MessageReadSerializer
from .serializers import ProjectChatAccessSerializer
from django.contrib.auth import get_user_model
from accounts.views import STAFF_ROLES
from issues.models import Issue
from api.serializers import IssueSerializer
from activity.utils import log_activity
from django.utils import timezone
from issues.models import Issue, IssueUpdate
from api.serializers import IssueUpdateSerializer
from resources.models import Resource
from api.serializers import ResourceSerializer
from api.serializers import ResourceUpdateSerializer
from api.serializers import ResourceTransactionSerializer
from resources.models import ResourceTransaction
from decimal import Decimal
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone
from django.http import HttpResponse
from rest_framework.parsers import JSONParser
from billing.models import Invoice, InvoiceItem, Payment
from .serializers import ( InvoiceSerializer,  InvoiceItemSerializer,PaymentSerializer,)
from notifications.models import Notification
from .serializers import NotificationSerializer
from reports.models import DailySiteReport
from .serializers import DailySiteReportSerializer
from .serializers import ProjectAssignmentSerializer
from assignments.models import ProjectAssignment
from projects.models import Project
from .serializers import UserManagementSerializer
from .serializers import ClientManagementSerializer
from accounts.views import is_admin_user
from activity.models import ActivityLog
from .serializers import ActivityLogSerializer
from clients.models import Client, ClientPasswordResetRequest
from django.contrib.auth.forms import SetPasswordForm
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_decode
from django.utils.encoding import force_str
from rest_framework_simplejwt.views import TokenObtainPairView
from .serializers import CustomTokenObtainPairSerializer
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import (
    JSONParser,
    MultiPartParser,
    FormParser,
)



class UserProfileAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        serializer = UserProfileSerializer(
            request.user,
            context={'request': request}
        )

        return Response(serializer.data)



class UserRolesPermissionsAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        serializer = UserRolesPermissionsSerializer(
            user,
            context={'request': request}
        )

        return Response(serializer.data)




class ProjectListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        # Admin can view all projects
        is_admin = user.roles.filter(name='Admin').exists()

        if is_admin:
            projects = Project.objects.all()
        else:
            # Other staff can view only actively assigned projects
            assigned_project_ids = ProjectAssignment.objects.filter(
                user=user,
                is_active=True
            ).values_list('project_id', flat=True).distinct()

            projects = Project.objects.filter(
                id__in=assigned_project_ids
            )

        serializer = ProjectSerializer(
            projects.order_by('-created_at'),
            many=True,
            context={'request': request}
        )

        return Response(serializer.data)



class ProjectDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        user = request.user

        project = get_object_or_404(
            Project.objects.select_related('client__user'),
            pk=pk
        )

        # Admin can access every project
        is_admin = user.roles.filter(name='Admin').exists()

        if is_admin:
            pass

        else:
            # Client can access only their own approved projects
            client_profile = getattr(user, 'client_profile', None)

            if client_profile:
                if (
                    not client_profile.is_active
                    or client_profile.access_status != 'approved'
                    or project.client_id != client_profile.id
                ):
                    raise NotFound("Project not found.")

            else:
                # Staff can access only actively assigned projects
                has_assignment = ProjectAssignment.objects.filter(
                    user=user,
                    project=project,
                    is_active=True
                ).exists()

                if not has_assignment:
                    raise NotFound("Project not found.")

        serializer = ProjectSerializer(
            project,
            context={'request': request}
        )

        return Response(serializer.data)




class DocumentDownloadAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        user = request.user

        is_admin = user.roles.filter(name='Admin').exists()

        if is_admin:
            documents = Document.objects.all()

        else:
            client_profile = getattr(user, 'client_profile', None)

            if client_profile:
                if (
                    client_profile.is_active
                    and client_profile.access_status == 'approved'
                ):
                    documents = Document.objects.filter(
                        project__client=client_profile,
                        client_visible=True
                    )
                else:
                    documents = Document.objects.none()

            else:
                permissions = get_user_permissions(user)

                if 'manage_documents' not in permissions:
                    return Response(
                        {'error': 'You do not have permission to download documents.'},
                        status=status.HTTP_403_FORBIDDEN
                    )

                assigned_project_ids = ProjectAssignment.objects.filter(
                    user=user,
                    is_active=True
                ).values_list('project_id', flat=True).distinct()

                documents = Document.objects.filter(
                    project_id__in=assigned_project_ids
                )

        document = get_object_or_404(documents, pk=pk)

        if not document.file:
            return Response(
                {'error': 'Document file not found.'},
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            file_handle = document.file.open('rb')

            response = FileResponse(
                file_handle,
                as_attachment=True,
                filename=document.file.name.split('/')[-1]
            )

            return response

        except (FileNotFoundError, OSError):
            return Response(
                {'error': 'The document file is unavailable.'},
                status=status.HTTP_404_NOT_FOUND
            )



class ProjectListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        # 1. Access control
        is_admin = user.roles.filter(name='Admin').exists()

        if is_admin:
            projects = Project.objects.all()

        else:
            client_profile = getattr(
                user, 'client_profile', None
            )

            if client_profile:
                if (
                    client_profile.is_active
                    and client_profile.access_status == 'approved'
                ):
                    projects = Project.objects.filter(
                        client=client_profile
                    )
                else:
                    projects = Project.objects.none()

            else:
                assigned_project_ids = (
                    ProjectAssignment.objects.filter(
                        user=user,
                        is_active=True
                    )
                    .values_list('project_id', flat=True)
                    .distinct()
                )

                projects = Project.objects.filter(
                    id__in=assigned_project_ids
                )

        # 2. Status filter
        project_status = request.query_params.get('status')

        valid_statuses = dict(Project.STATUS_CHOICES)

        if project_status:
            if project_status not in valid_statuses:
                return Response(
                    {'error': 'Invalid project status.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            projects = projects.filter(status=project_status)

        # 3. Search filter
        search_query = request.query_params.get('search')

        if search_query:
            projects = projects.filter(
                models.Q(name__icontains=search_query) |
                models.Q(project_code__icontains=search_query)
            )

        projects = projects.select_related(
            'client__user'
        ).order_by('-created_at')

        # 4. Pagination
        page_number = request.query_params.get('page', 1)

        try:
            page_size = int(
                request.query_params.get('page_size', 10)
            )
        except (TypeError, ValueError):
            page_size = 10

        page_size = max(1, min(page_size, 100))

        paginator = Paginator(projects, page_size)
        page_obj = paginator.get_page(page_number)

        serializer = ProjectSerializer(
            page_obj.object_list,
            many=True,
            context={'request': request}
        )

        return Response({
            'count': paginator.count,
            'total_pages': paginator.num_pages,
            'current_page': page_obj.number,
            'page_size': page_size,
            'next': page_obj.next_page_number()
                if page_obj.has_next() else None,
            'previous': page_obj.previous_page_number()
                if page_obj.has_previous() else None,
            'results': serializer.data
        })




class ProjectStageListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        # Admin: All project stages
        is_admin = user.roles.filter(name='Admin').exists()

        if is_admin:
            stages = ProjectStage.objects.all()

        else:
            # Client access
            client_profile = getattr(user, 'client_profile', None)

            if client_profile:
                if (
                    client_profile.is_active
                    and client_profile.access_status == 'approved'
                ):
                    stages = ProjectStage.objects.filter(
                        project__client=client_profile,
                        client_visible=True
                    )
                else:
                    stages = ProjectStage.objects.none()

            # Staff access
            else:
                assigned_project_ids = (
                    ProjectAssignment.objects.filter(
                        user=user,
                        is_active=True
                    )
                    .values_list('project_id', flat=True)
                    .distinct()
                )

                stages = ProjectStage.objects.filter(
                    project_id__in=assigned_project_ids
                )

        stages = stages.select_related(
            'project',
            'project__client__user'
        ).prefetch_related(
            'assigned_users',
            'progress_updates',
            'progress_updates__updated_by'
        ).order_by(
            'project__project_code',
            'order'
        )

        serializer = ProjectStageSerializer(
            stages,
            many=True,
            context={'request': request}
        )

        return Response({
            'count': stages.count(),
            'results': serializer.data
        })




class ProjectStageDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get_object(self, user, pk):
        is_admin = user.roles.filter(name='Admin').exists()

        if is_admin:
            return ProjectStage.objects.filter(pk=pk).first()

        client_profile = getattr(user, 'client_profile', None)

        if client_profile:
            if (
                client_profile.is_active
                and client_profile.access_status == 'approved'
            ):
                return ProjectStage.objects.filter(
                    pk=pk,
                    project__client=client_profile,
                    client_visible=True
                ).first()

            return None

        assigned_project_ids = (
            ProjectAssignment.objects.filter(
                user=user,
                is_active=True
            )
            .values_list('project_id', flat=True)
            .distinct()
        )

        return ProjectStage.objects.filter(
            pk=pk,
            project_id__in=assigned_project_ids
        ).first()

    def get(self, request, pk):
        stage = self.get_object(request.user, pk)

        if stage is None:
            return Response(
                {'error': 'Stage not found.'},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = ProjectStageSerializer(
            stage,
            context={'request': request}
        )

        return Response(serializer.data)



class ProgressUpdateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        user = request.user

        stage = get_object_or_404(
            ProjectStage.objects.select_related('project'),
            pk=pk
        )

        project = stage.project

        is_admin = user.roles.filter(
            name='Admin'
        ).exists()

        if not is_admin:

            client_profile = getattr(
                user,
                'client_profile',
                None
            )

            if client_profile:

                if (
                    not client_profile.is_active
                    or client_profile.access_status != 'approved'
                    or project.client_id != client_profile.id
                    or not stage.client_visible
                ):
                    return Response(
                        {'error': 'Stage not found.'},
                        status=status.HTTP_404_NOT_FOUND
                    )

            else:

                has_assignment = ProjectAssignment.objects.filter(
                    project=project,
                    user=user,
                    is_active=True
                ).exists()

                if not has_assignment:
                    return Response(
                        {'error': 'Stage not found.'},
                        status=status.HTTP_404_NOT_FOUND
                    )

        progress_updates = ProgressUpdate.objects.filter(
            stage=stage
        ).select_related(
            'updated_by'
        ).order_by(
            '-update_date',
            '-created_at'
        )

        serializer = ProgressUpdateSerializer(
            progress_updates,
            many=True
        )

        return Response({
            'stage_id': stage.id,
            'stage_name': stage.name,
            'current_progress': stage.progress,
            'current_status': stage.status,
            'count': progress_updates.count(),
            'results': serializer.data
        })

    def post(self, request, pk):
        user = request.user

        stage = get_object_or_404(
            ProjectStage.objects.select_related('project'),
            pk=pk
        )

        project = stage.project

        if project.status == 'completed':
            return Response(
                {'error': 'Completed projects cannot receive progress updates.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        is_admin = user.roles.filter(
            name='Admin'
        ).exists()

        if not is_admin:

            allowed_roles = [
                'Architect',
                'Civil Engineer',
                'Project Manager',
                'Site Manager',
                'Site Engineer',
            ]

            has_allowed_role = ProjectAssignment.objects.filter(
                project=project,
                user=user,
                is_active=True,
                role__name__in=allowed_roles
            ).exists()

            is_assigned_to_stage = stage.assigned_users.filter(
                pk=user.pk
            ).exists()

            if not has_allowed_role or not is_assigned_to_stage:
                return Response(
                    {'error': 'You do not have permission to update this stage.'},
                    status=status.HTTP_403_FORBIDDEN
                )

        serializer = ProgressUpdateSerializer(
            data=request.data
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        progress = serializer.validated_data['progress']

        if not 0 <= progress <= 100:
            return Response(
                {'error': 'Progress must be between 0 and 100.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        progress_update = ProgressUpdate.objects.create(
            stage=stage,
            progress=progress,
            remarks=serializer.validated_data.get('remarks', ''),
            update_date=serializer.validated_data['update_date'],
            updated_by=user
        )

        response_serializer = ProgressUpdateSerializer(
            progress_update
        )

        return Response(
            {
                'message': 'Progress updated successfully.',
                'progress_update': response_serializer.data,
                'stage_progress': stage.progress,
                'stage_status': stage.status,
                'project_progress': project.progress,
            },
            status=status.HTTP_201_CREATED
        )




# --------------------------------------------------
# TASK LIST API
# --------------------------------------------------

class TaskListAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        user = request.user

        # Admin access
        is_admin = user.roles.filter(
            name='Admin'
        ).exists()

        # Check manage_tasks permission
        if not is_admin:

            permissions = get_user_permissions(user)

            if 'manage_tasks' not in permissions:
                return Response(
                    {
                        'error': 'You do not have permission to view tasks.'
                    },
                    status=status.HTTP_403_FORBIDDEN
                )

        # Exclude completed projects
        tasks = Task.objects.exclude(
            project__status='completed'
        )

        # Admin can view all tasks
        if not is_admin:

            assigned_project_ids = ProjectAssignment.objects.filter(
                user=user,
                is_active=True,
                project__status__in=[
                    'planning',
                    'ongoing',
                    'on_hold',
                    'cancelled',
                ]
            ).values_list(
                'project_id',
                flat=True
            ).distinct()

            tasks = tasks.filter(
                project_id__in=assigned_project_ids
            )

        # Optimize database queries
        tasks = tasks.select_related(
            'project',
            'project__client',
            'stage',
            'assigned_to'
        ).order_by(
            '-created_at'
        )

        serializer = TaskSerializer(
            tasks,
            many=True,
            context={
                'request': request
            }
        )

        return Response({
            'count': tasks.count(),
            'results': serializer.data
        })



# --------------------------------------------------
# CREATE TASK API
# --------------------------------------------------

class TaskCreateAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):

        user = request.user

        is_admin = user.roles.filter(
            name='Admin'
        ).exists()

        # Check permission
        if not is_admin:

            permissions = get_user_permissions(user)

            if 'manage_tasks' not in permissions:
                return Response(
                    {'error': 'You do not have permission to create tasks.'},
                    status=status.HTTP_403_FORBIDDEN
                )

        # Get project (completed projects excluded)
        project = get_object_or_404(
            Project.objects.exclude(status='completed'),
            pk=pk
        )

        # Check project assignment
        if not is_admin:

            has_assignment = ProjectAssignment.objects.filter(
                project=project,
                user=user,
                is_active=True
            ).exists()

            if not has_assignment:
                return Response(
                    {'error': 'You do not have access to this project.'},
                    status=status.HTTP_403_FORBIDDEN
                )

        # Validate serializer data
        serializer = TaskSerializer(
            data=request.data,
            context={
                'request': request,
                'project': project
            }
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        # Create task under selected project
        task = serializer.save(
            project=project
        )

        # Return created task
        response_serializer = TaskSerializer(
            task,
            context={'request': request}
        )

        return Response(
            {
                'message': 'Task created successfully.',
                'task': response_serializer.data
            },
            status=status.HTTP_201_CREATED
        )



# --------------------------------------------------
# TASK DETAIL API
# --------------------------------------------------

class TaskDetailAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):

        user = request.user

        is_admin = user.roles.filter(
            name='Admin'
        ).exists()

        # Check permission
        if not is_admin:

            permissions = get_user_permissions(user)

            if 'manage_tasks' not in permissions:
                return Response(
                    {'error': 'You do not have permission to view tasks.'},
                    status=status.HTTP_403_FORBIDDEN
                )

        # Exclude completed projects
        tasks = Task.objects.exclude(
            project__status='completed'
        )

        # Restrict staff to their active projects
        if not is_admin:

            assigned_project_ids = ProjectAssignment.objects.filter(
                user=user,
                is_active=True
            ).values_list(
                'project_id',
                flat=True
            ).distinct()

            tasks = tasks.filter(
                project_id__in=assigned_project_ids
            )

        task = get_object_or_404(
            tasks.select_related(
                'project',
                'project__client',
                'stage',
                'assigned_to'
            ),
            pk=pk
        )

        serializer = TaskSerializer(
            task,
            context={'request': request}
        )

        return Response(serializer.data)



    # PUT - Complete Task Update
    def put(self, request, pk):

        return self.update_task(request, pk, partial=False)

    # PATCH - Partial Task Update
    def patch(self, request, pk):

        return self.update_task(request, pk, partial=True)

    # Common Update Logic
    def update_task(self, request, pk, partial=False):

        user = request.user

        is_admin = user.roles.filter(
            name='Admin'
        ).exists()

        # Check permission
        if not is_admin:

            permissions = get_user_permissions(user)

            if 'manage_tasks' not in permissions:
                return Response(
                    {'error': 'You do not have permission to update tasks.'},
                    status=status.HTTP_403_FORBIDDEN
                )

        # Get task
        task = get_object_or_404(
            Task.objects.exclude(project__status='completed'),
            pk=pk
        )

        # Check project assignment
        if not is_admin:

            has_assignment = ProjectAssignment.objects.filter(
                user=user,
                project=task.project,
                is_active=True
            ).exists()

            if not has_assignment:
                return Response(
                    {'error': 'You are not assigned to this project.'},
                    status=status.HTTP_403_FORBIDDEN
                )

        # Validate and update
        serializer = TaskSerializer(
            task,
            data=request.data,
            partial=partial,
            context={
                'request': request,
                'project': task.project
            }
        )

        if serializer.is_valid():

            serializer.save()

            return Response({
                'message': 'Task updated successfully.',
                'task': serializer.data
            }, status=status.HTTP_200_OK)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )



    # DELETE - Delete Task
    def delete(self, request, pk):

        user = request.user

        is_admin = user.roles.filter(
            name='Admin'
        ).exists()

        # Check permission
        if not is_admin:

            permissions = get_user_permissions(user)

            if 'manage_tasks' not in permissions:
                return Response(
                    {'error': 'You do not have permission to delete tasks.'},
                    status=status.HTTP_403_FORBIDDEN
                )

        # Get task
        task = get_object_or_404(
            Task.objects.exclude(project__status='completed'),
            pk=pk
        )

        # Check project assignment
        if not is_admin:

            has_assignment = ProjectAssignment.objects.filter(
                user=user,
                project=task.project,
                is_active=True
            ).exists()

            if not has_assignment:
                return Response(
                    {'error': 'You are not assigned to this project.'},
                    status=status.HTTP_403_FORBIDDEN
                )

        task.delete()

        return Response(
            {'message': 'Task deleted successfully.'},
            status=status.HTTP_200_OK
        )





class TaskProgressUpdateAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get_task(self, request, pk):

        user = request.user

        is_admin = user.roles.filter(
            name='Admin'
        ).exists()

        if not is_admin:

            permissions = get_user_permissions(user)

            if 'manage_tasks' not in permissions:
                return None, Response(
                    {'error': 'You do not have permission to manage tasks.'},
                    status=status.HTTP_403_FORBIDDEN
                )

        task = get_object_or_404(
            Task.objects.exclude(project__status='completed'),
            pk=pk
        )

        if not is_admin:

            has_assignment = ProjectAssignment.objects.filter(
                user=user,
                project=task.project,
                is_active=True
            ).exists()

            if not has_assignment:
                return None, Response(
                    {'error': 'You are not assigned to this project.'},
                    status=status.HTTP_403_FORBIDDEN
                )

        return task, None

    # GET - Progress History
    def get(self, request, pk):

        task, error = self.get_task(request, pk)

        if error:
            return error

        updates = task.progress_updates.all()

        serializer = TaskProgressUpdateSerializer(
            updates,
            many=True
        )

        return Response({
            'task_id': task.id,
            'task_title': task.title,
            'current_progress': task.progress,
            'history_count': updates.count(),
            'history': serializer.data
        })

    # POST - Create Progress Update
    def post(self, request, pk):

        task, error = self.get_task(request, pk)

        if error:
            return error

        serializer = TaskProgressUpdateSerializer(
            data=request.data
        )

        if serializer.is_valid():

            serializer.save(
                task=task,
                updated_by=request.user,
                update_date=serializer.validated_data.get(
                    'update_date',
                    timezone.localdate()
                )
            )

            return Response({
                'message': 'Task progress updated successfully.',
                'task_progress': serializer.data,
                'current_task_progress': task.progress,
                'task_status': task.status
            }, status=status.HTTP_201_CREATED)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )



# --------------------------------------------------
# DOCUMENT LIST API
# --------------------------------------------------

class DocumentListAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        user = request.user

        is_admin = user.roles.filter(
            name='Admin'
        ).exists()

        # Admin Access
        if is_admin:

            documents = Document.objects.all()

        else:

            client_profile = getattr(
                user,
                'client_profile',
                None
            )

            # Client Access
            if client_profile:

                if (
                    client_profile.is_active
                    and client_profile.access_status == 'approved'
                ):

                    documents = Document.objects.filter(
                        project__client=client_profile,
                        client_visible=True
                    )

                else:

                    documents = Document.objects.none()

            # Staff Access
            else:

                permissions = get_user_permissions(user)

                if 'manage_documents' not in permissions:
                    return Response(
                        {
                            'error': 'You do not have permission to view documents.'
                        },
                        status=status.HTTP_403_FORBIDDEN
                    )

                assigned_project_ids = (
                    ProjectAssignment.objects.filter(
                        user=user,
                        is_active=True
                    )
                    .values_list(
                        'project_id',
                        flat=True
                    )
                    .distinct()
                )

                documents = Document.objects.filter(
                    project_id__in=assigned_project_ids
                )

        # Optimize database queries
        documents = documents.select_related(
            'project',
            'project__client',
            'stage',
            'task',
            'uploaded_by'
        ).order_by(
            '-created_at'
        )

        # Serialize documents
        serializer = DocumentSerializer(
            documents,
            many=True,
            context={'request': request}
        )

        return Response({
            'count': documents.count(),
            'results': serializer.data
        })


class DocumentDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get_document(self, request, pk):
        user = request.user

        is_admin = user.roles.filter(name='Admin').exists()

        if is_admin:
            documents = Document.objects.all()

        else:
            client_profile = getattr(user, 'client_profile', None)

            if client_profile:
                if (
                    client_profile.is_active
                    and client_profile.access_status == 'approved'
                ):
                    documents = Document.objects.filter(
                        project__client=client_profile,
                        client_visible=True
                    )
                else:
                    documents = Document.objects.none()

            else:
                permissions = get_user_permissions(user)

                if 'manage_documents' not in permissions:
                    return None, Response(
                        {'error': 'You do not have permission to access documents.'},
                        status=status.HTTP_403_FORBIDDEN
                    )

                assigned_project_ids = ProjectAssignment.objects.filter(
                    user=user,
                    is_active=True
                ).values_list('project_id', flat=True).distinct()

                documents = Document.objects.filter(
                    project_id__in=assigned_project_ids
                )

        document = get_object_or_404(
            documents.select_related(
                'project', 'project__client',
                'stage', 'task', 'uploaded_by'
            ),
            pk=pk
        )

        return document, None

    def get(self, request, pk):
        document, error = self.get_document(request, pk)

        if error:
            return error

        serializer = DocumentSerializer(
            document,
            context={'request': request}
        )

        return Response(serializer.data, status=status.HTTP_200_OK)

    def put(self, request, pk):
        return self.update_document(request, pk, partial=False)

    def patch(self, request, pk):
        return self.update_document(request, pk, partial=True)

    def update_document(self, request, pk, partial=False):
        user = request.user
        is_admin = user.roles.filter(name='Admin').exists()

        if not is_admin:
            permissions = get_user_permissions(user)

            if 'manage_documents' not in permissions:
                return Response(
                    {'error': 'You do not have permission to update documents.'},
                    status=status.HTTP_403_FORBIDDEN
                )

        document, error = self.get_document(request, pk)

        if error:
            return error

        serializer = DocumentSerializer(
            document,
            data=request.data,
            partial=partial,
            context={'request': request}
        )

        if serializer.is_valid():
            stage = serializer.validated_data.get(
                'stage', document.stage
            )
            task = serializer.validated_data.get(
                'task', document.task
            )

            if stage and stage.project_id != document.project_id:
                return Response(
                    {'error': 'Selected stage does not belong to this project.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if task and task.project_id != document.project_id:
                return Response(
                    {'error': 'Selected task does not belong to this project.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            updated_document = serializer.save()

            return Response(
                DocumentSerializer(
                    updated_document,
                    context={'request': request}
                ).data,
                status=status.HTTP_200_OK
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    def delete(self, request, pk):
        user = request.user

        is_admin = user.roles.filter(name='Admin').exists()

        if not is_admin:
            permissions = get_user_permissions(user)

            if 'manage_documents' not in permissions:
                return Response(
                    {'error': 'You do not have permission to delete documents.'},
                    status=status.HTTP_403_FORBIDDEN
                )

        document, error = self.get_document(request, pk)

        if error:
            return error

        document.delete()

        return Response(
            {'message': 'Document deleted successfully.'},
            status=status.HTTP_200_OK
        )



class DocumentUploadAPIView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request, project_id):
        user = request.user

        project = get_object_or_404(Project, pk=project_id)

        is_admin = user.roles.filter(name='Admin').exists()

        if not is_admin:
            permissions = get_user_permissions(user)

            if 'manage_documents' not in permissions:
                return Response(
                    {'error': 'You do not have permission to upload documents.'},
                    status=status.HTTP_403_FORBIDDEN
                )

            has_assignment = ProjectAssignment.objects.filter(
                user=user,
                project=project,
                is_active=True
            ).exists()

            if not has_assignment:
                return Response(
                    {'error': 'You are not assigned to this project.'},
                    status=status.HTTP_403_FORBIDDEN
                )

        serializer = DocumentSerializer(
            data=request.data,
            context={'request': request}
        )

        if serializer.is_valid():
            stage = serializer.validated_data.get('stage')
            task = serializer.validated_data.get('task')

            if stage and stage.project_id != project.id:
                return Response(
                    {'error': 'Selected stage does not belong to this project.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if task and task.project_id != project.id:
                return Response(
                    {'error': 'Selected task does not belong to this project.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            document = serializer.save(
                project=project,
                uploaded_by=user
            )

            return Response(
                DocumentSerializer(
                    document,
                    context={'request': request}
                ).data,
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )



class MediaListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        is_admin = user.roles.filter(name='Admin').exists()

        if is_admin:
            media_items = Media.objects.all()

        else:
            client_profile = getattr(user, 'client_profile', None)

            if client_profile:
                if (
                    client_profile.is_active
                    and client_profile.access_status == 'approved'
                ):
                    media_items = Media.objects.filter(
                        project__client=client_profile,
                        client_visible=True
                    )
                else:
                    media_items = Media.objects.none()

            else:
                permissions = get_user_permissions(user)

                if 'manage_media' not in permissions:
                    return Response(
                        {
                            'error': 'You do not have permission to view project media.'
                        },
                        status=status.HTTP_403_FORBIDDEN
                    )

                assigned_project_ids = ProjectAssignment.objects.filter(
                    user=user,
                    is_active=True
                ).values_list(
                    'project_id',
                    flat=True
                ).distinct()

                user_roles = user.roles.all()

                media_items = Media.objects.filter(
                    project_id__in=assigned_project_ids
                ).filter(
                    Q(allowed_roles__isnull=True) |
                    Q(allowed_roles__in=user_roles)
                ).distinct()

        media_items = media_items.select_related(
            'project',
            'project__client',
            'stage',
            'task',
            'daily_report',
            'uploaded_by'
        ).prefetch_related(
            'allowed_roles'
        ).order_by('-created_at')

        serializer = MediaSerializer(
            media_items,
            many=True,
            context={'request': request}
        )

        return Response(
            {
                'count': media_items.count(),
                'results': serializer.data
            },
            status=status.HTTP_200_OK
        )

class MediaDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        user = request.user
        is_admin = user.roles.filter(name='Admin').exists()

        if is_admin:
            media_items = Media.objects.all()

        else:
            client_profile = getattr(user, 'client_profile', None)

            if client_profile:
                if (
                    client_profile.is_active
                    and client_profile.access_status == 'approved'
                ):
                    media_items = Media.objects.filter(
                        project__client=client_profile,
                        client_visible=True
                    )
                else:
                    media_items = Media.objects.none()

            else:
                permissions = get_user_permissions(user)

                if 'manage_media' not in permissions:
                    return Response(
                        {'error': 'You do not have permission to view project media.'},
                        status=status.HTTP_403_FORBIDDEN
                    )

                assigned_project_ids = ProjectAssignment.objects.filter(
                    user=user,
                    is_active=True
                ).values_list('project_id', flat=True).distinct()

                user_roles = user.roles.all()

                media_items = Media.objects.filter(
                    project_id__in=assigned_project_ids
                ).filter(
                    Q(allowed_roles__isnull=True) |
                    Q(allowed_roles__in=user_roles)
                ).distinct()

        media_item = get_object_or_404(
            media_items.select_related(
                'project',
                'stage',
                'task',
                'daily_report',
                'uploaded_by'
            ).prefetch_related('allowed_roles'),
            pk=pk
        )

        serializer = MediaSerializer(
            media_item,
            context={'request': request}
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )



class MediaUploadAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, project_id):
        user = request.user

        # Admin permission
        is_admin = user.roles.filter(name='Admin').exists()

        # Get project
        project = get_object_or_404(Project, pk=project_id)

        # Only Admin and authorized staff can upload
        if not is_admin:
            client_profile = getattr(user, 'client_profile', None)

            if client_profile:
                return Response(
                    {'error': 'Clients are not allowed to upload media.'},
                    status=status.HTTP_403_FORBIDDEN
                )

            permissions = get_user_permissions(user)

            if 'manage_media' not in permissions:
                return Response(
                    {'error': 'You do not have permission to upload media.'},
                    status=status.HTTP_403_FORBIDDEN
                )

            has_assignment = ProjectAssignment.objects.filter(
                user=user,
                project=project,
                is_active=True
            ).exists()

            if not has_assignment:
                return Response(
                    {'error': 'You are not assigned to this project.'},
                    status=status.HTTP_403_FORBIDDEN
                )

        # File validation
        uploaded_file = request.FILES.get('file')

        if not uploaded_file:
            return Response(
                {'error': 'Please select a media file.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if uploaded_file.size > 50 * 1024 * 1024:
            return Response(
                {'error': 'File size cannot exceed 50 MB.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        media_type = request.data.get('media_type')

        allowed_extensions = {
            'photo': ['jpg', 'jpeg', 'png', 'webp'],
            '2d_drawing': ['jpg', 'jpeg', 'png', 'webp', 'pdf'],
            'video': ['mp4', 'webm', 'mov'],
            '3d_image': ['jpg', 'jpeg', 'png', 'webp'],
            '3d_model': ['glb', 'gltf'],
        }

        extension = os.path.splitext(uploaded_file.name)[1].lower().lstrip('.')

        if media_type not in allowed_extensions:
            return Response(
                {'error': 'Invalid media type.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if extension not in allowed_extensions[media_type]:
            return Response(
                {
                    'error': 'Invalid file extension for this media type.',
                    'allowed_extensions': allowed_extensions[media_type]
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Validate related objects belong to this project
        serializer = MediaSerializer(
            data=request.data,
            context={'request': request}
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        validated_data = serializer.validated_data

        stage = validated_data.get('stage')
        task = validated_data.get('task')
        daily_report = validated_data.get('daily_report')

        if stage and stage.project_id != project.id:
            return Response(
                {'error': 'Selected stage does not belong to this project.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if task and task.project_id != project.id:
            return Response(
                {'error': 'Selected task does not belong to this project.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if daily_report and daily_report.project_id != project.id:
            return Response(
                {'error': 'Selected daily report does not belong to this project.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Save media
        media = serializer.save(
            project=project,
            uploaded_by=user
        )

        response_serializer = MediaSerializer(
            media,
            context={'request': request}
        )

        return Response(
            {
                'message': 'Media uploaded successfully.',
                'media': response_serializer.data
            },
            status=status.HTTP_201_CREATED
        )


class MediaUpdateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        return self.update_media(request, pk, partial=False)

    def patch(self, request, pk):
        return self.update_media(request, pk, partial=True)

    def update_media(self, request, pk, partial=False):
        user = request.user
        is_admin = user.roles.filter(name='Admin').exists()

        media = get_object_or_404(Media, pk=pk)

        # Permission check
        if not is_admin:
            if getattr(user, 'client_profile', None):
                return Response(
                    {'error': 'Clients cannot update project media.'},
                    status=status.HTTP_403_FORBIDDEN
                )

            permissions = get_user_permissions(user)

            if 'manage_media' not in permissions:
                return Response(
                    {'error': 'You do not have permission to update media.'},
                    status=status.HTTP_403_FORBIDDEN
                )

            has_assignment = ProjectAssignment.objects.filter(
                user=user,
                project=media.project,
                is_active=True
            ).exists()

            if not has_assignment:
                return Response(
                    {'error': 'You are not assigned to this project.'},
                    status=status.HTTP_403_FORBIDDEN
                )

        # Validate serializer data
        serializer = MediaSerializer(
            media,
            data=request.data,
            partial=partial,
            context={'request': request}
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        validated_data = serializer.validated_data

        stage = validated_data.get('stage', media.stage)
        task = validated_data.get('task', media.task)
        daily_report = validated_data.get(
            'daily_report', media.daily_report
        )
        media_type = validated_data.get('media_type', media.media_type)

        # Validate project relationships
        if stage and stage.project_id != media.project_id:
            return Response(
                {'error': 'Selected stage does not belong to this project.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if task and task.project_id != media.project_id:
            return Response(
                {'error': 'Selected task does not belong to this project.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if daily_report and daily_report.project_id != media.project_id:
            return Response(
                {'error': 'Selected daily report does not belong to this project.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Validate file size and extension
        uploaded_file = request.FILES.get('file')

        file_to_check = uploaded_file if uploaded_file else media.file

        if uploaded_file and uploaded_file.size > 50 * 1024 * 1024:
            return Response(
                {'error': 'File size cannot exceed 50 MB.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        allowed_extensions = {
            'photo': ['jpg', 'jpeg', 'png', 'webp'],
            '2d_drawing': ['jpg', 'jpeg', 'png', 'webp', 'pdf'],
            'video': ['mp4', 'webm', 'mov'],
            '3d_image': ['jpg', 'jpeg', 'png', 'webp'],
            '3d_model': ['glb', 'gltf'],
        }

        extension = os.path.splitext(file_to_check.name)[1].lower().lstrip('.')

        if media_type not in allowed_extensions:
            return Response(
                {'error': 'Invalid media type.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if extension not in allowed_extensions[media_type]:
            return Response(
                {
                    'error': 'Invalid file extension for this media type.',
                    'allowed_extensions': allowed_extensions[media_type]
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Save changes
        updated_media = serializer.save()

        response_serializer = MediaSerializer(
            updated_media,
            context={'request': request}
        )

        return Response(
            {
                'message': 'Media updated successfully.',
                'media': response_serializer.data
            },
            status=status.HTTP_200_OK
        )

class MediaDeleteAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        user = request.user
        is_admin = user.roles.filter(name='Admin').exists()

        media = get_object_or_404(Media, pk=pk)

        if not is_admin:
            if getattr(user, 'client_profile', None):
                return Response(
                    {'error': 'Clients cannot delete project media.'},
                    status=status.HTTP_403_FORBIDDEN
                )

            permissions = get_user_permissions(user)

            if 'manage_media' not in permissions:
                return Response(
                    {'error': 'You do not have permission to delete media.'},
                    status=status.HTTP_403_FORBIDDEN
                )

            has_assignment = ProjectAssignment.objects.filter(
                user=user,
                project=media.project,
                is_active=True
            ).exists()

            if not has_assignment:
                return Response(
                    {'error': 'You are not assigned to this project.'},
                    status=status.HTTP_403_FORBIDDEN
                )

        media.delete()

        return Response(
            {'message': 'Media deleted successfully.'},
            status=status.HTTP_200_OK
        )


class MediaDownloadAPIView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get(self, request, pk):
        user = request.user
        is_admin = user.roles.filter(name='Admin').exists()

        if is_admin:
            media_items = Media.objects.all()

        else:
            client_profile = getattr(user, 'client_profile', None)

            if client_profile:
                if (
                    client_profile.is_active
                    and client_profile.access_status == 'approved'
                ):
                    media_items = Media.objects.filter(
                        project__client=client_profile,
                        client_visible=True
                    )
                else:
                    media_items = Media.objects.none()

            else:
                permissions = get_user_permissions(user)

                if 'manage_media' not in permissions:
                    return Response(
                        {'error': 'You do not have permission to download media.'},
                        status=status.HTTP_403_FORBIDDEN
                    )

                assigned_project_ids = ProjectAssignment.objects.filter(
                    user=user,
                    is_active=True
                ).values_list('project_id', flat=True).distinct()

                user_roles = user.roles.all()

                media_items = Media.objects.filter(
                    project_id__in=assigned_project_ids
                ).filter(
                    Q(allowed_roles__isnull=True) |
                    Q(allowed_roles__in=user_roles)
                ).distinct()

        media = get_object_or_404(media_items, pk=pk)

        if not media.file:
            return Response(
                {'error': 'Media file not found.'},
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            file_handle = media.file.open('rb')
        except (FileNotFoundError, OSError, ValueError):
            return Response(
                {'error': 'Media file is unavailable.'},
                status=status.HTTP_404_NOT_FOUND
            )

        filename = os.path.basename(media.file.name)

        content_type, _ = mimetypes.guess_type(filename)

        response = FileResponse(
            file_handle,
            as_attachment=True,
            filename=filename,
            content_type=content_type or 'application/octet-stream'
        )

        return response

class ProjectMessageListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    parser_classes = [
        JSONParser,
        MultiPartParser,
        FormParser,
    ]

    def get(self, request, project_id):
        user = request.user

        # Completed projects cannot be accessed
        project = get_object_or_404(
            Project.objects.exclude(status='completed'),
            id=project_id
        )

        # Client access: only their own project
        is_client = (
            project.client.user_id == user.id
        )

        # Staff permissions
        is_admin = user.roles.filter(
            name='Admin'
        ).exists()

        is_project_manager = ProjectAssignment.objects.filter(
            project=project,
            user=user,
            role__name='Project Manager',
            is_active=True
        ).exists()

        has_chat_access = ProjectChatAccess.objects.filter(
            project=project,
            user=user,
            is_active=True
        ).exists()

        if not (
            is_client or
            is_admin or
            is_project_manager or
            has_chat_access
        ):
            return Response(
                {'error': 'You do not have access to this project chat.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Get active messages
        project_messages = Message.objects.filter(
            project=project,
            is_active=True
        ).select_related(
            'sender',
            'project'
        ).order_by('sent_at')

        # Mark current user's unread messages as read
        unread_messages = project_messages.exclude(
            sender=user
        )

        for message in unread_messages:
            MessageRead.objects.update_or_create(
                message=message,
                user=user,
                defaults={
                    'is_read': True,
                    'read_at': timezone.now()
                }
            )

        serializer = MessageSerializer(
            project_messages,
            many=True,
            context={'request': request}
        )

        return Response(
            {
                'project_id': project.id,
                'project_name': project.name,
                'count': project_messages.count(),
                'results': serializer.data
            },
            status=status.HTTP_200_OK
        )

    def post(self, request, project_id):
        user = request.user

        # Get active project
        project = get_object_or_404(
            Project.objects.exclude(status='completed'),
            id=project_id
        )

        # Client access: only their own project
        is_client = (
            project.client.user_id == user.id
        )

        # Staff permissions
        is_admin = user.roles.filter(
            name='Admin'
        ).exists()

        is_project_manager = ProjectAssignment.objects.filter(
            project=project,
            user=user,
            role__name='Project Manager',
            is_active=True
        ).exists()

        has_chat_access = ProjectChatAccess.objects.filter(
            project=project,
            user=user,
            is_active=True
        ).exists()

        if not (
            is_client or
            is_admin or
            is_project_manager or
            has_chat_access
        ):
            return Response(
                {'error': 'You do not have access to this project chat.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Get message and attachment
        message_text = request.data.get('message', '').strip()
        attachment = request.FILES.get('attachment')

        # Validate empty message
        if not message_text and not attachment:
            return Response(
                {'error': 'Message or attachment is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Validate message length
        if len(message_text) > 2000:
            return Response(
                {'error': 'Message cannot exceed 2000 characters.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Validate attachment
        if attachment:
            allowed_extensions = [
                '.pdf', '.jpg', '.jpeg', '.png',
                '.doc', '.docx', '.xls', '.xlsx'
            ]

            extension = os.path.splitext(
                attachment.name
            )[1].lower()

            if extension not in allowed_extensions:
                return Response(
                    {'error': 'Unsupported attachment file type.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if attachment.size > 10 * 1024 * 1024:
                return Response(
                    {'error': 'Attachment cannot exceed 10 MB.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        # Create message
        new_message = Message.objects.create(
            project=project,
            sender=user,
            message=message_text,
            attachment=attachment
        )

        serializer = MessageSerializer(
            new_message,
            context={'request': request}
        )

        return Response(
            {
                'message': 'Message sent successfully.',
                'data': serializer.data
            },
            status=status.HTTP_201_CREATED
        )



class MessageDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, message_id):
        user = request.user

        # Staff-only access
        if not is_staff_user(user):
            return Response(
                {'error': 'Only staff members can access messages.'},
                status=status.HTTP_403_FORBIDDEN
            )

        message = get_object_or_404(
            Message.objects.select_related('project', 'sender'),
            id=message_id,
            is_active=True,
            project__status__in=[
                'planning', 'ongoing', 'on_hold', 'cancelled'
            ]
        )

        project = message.project

        is_admin = user.roles.filter(name='Admin').exists()

        is_project_manager = ProjectAssignment.objects.filter(
            project=project,
            user=user,
            role__name='Project Manager',
            is_active=True
        ).exists()

        has_chat_access = ProjectChatAccess.objects.filter(
            project=project,
            user=user,
            is_active=True
        ).exists()

        if not (is_admin or is_project_manager or has_chat_access):
            return Response(
                {'error': 'You do not have access to this project chat.'},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = MessageSerializer(
            message,
            context={'request': request}
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

class MessageDeleteAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, message_id):
        user = request.user

        # Admin-only access
        if not user.roles.filter(name='Admin').exists():
            return Response(
                {'error': 'Only Admin can delete messages.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Get active message from non-completed project
        message = get_object_or_404(
            Message.objects.filter(
                is_active=True,
                project__status__in=[
                    'planning',
                    'ongoing',
                    'on_hold',
                    'cancelled'
                ]
            ),
            id=message_id
        )

        # Soft delete
        message.is_active = False
        message.save(update_fields=['is_active'])

        return Response(
            {
                'message': 'Message deleted successfully.'
            },
            status=status.HTTP_200_OK
        )

class MessageAttachmentDownloadAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, message_id):
        user = request.user

        # Get active message from non-completed project
        message = get_object_or_404(
            Message.objects.select_related(
                'project',
                'sender',
                'project__client'
            ),
            id=message_id,
            is_active=True,
            project__status__in=[
                'planning',
                'ongoing',
                'on_hold',
                'cancelled'
            ]
        )

        project = message.project

        # Client access: only their own project
        is_client = (
            project.client.user_id == user.id
        )

        # Admin access
        is_admin = user.roles.filter(
            name='Admin'
        ).exists()

        # Project Manager access
        is_project_manager = ProjectAssignment.objects.filter(
            project=project,
            user=user,
            role__name='Project Manager',
            is_active=True
        ).exists()

        # Granted chat access
        has_chat_access = ProjectChatAccess.objects.filter(
            project=project,
            user=user,
            is_active=True
        ).exists()

        # Check project chat permission
        if not (
            is_client or
            is_admin or
            is_project_manager or
            has_chat_access
        ):
            return Response(
                {
                    'error': 'You do not have access to this project chat.'
                },
                status=status.HTTP_403_FORBIDDEN
            )

        # Check attachment
        if not message.attachment:
            return Response(
                {
                    'error': 'No attachment found for this message.'
                },
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            file_handle = message.attachment.open('rb')

            return FileResponse(
                file_handle,
                as_attachment=True,
                filename=os.path.basename(
                    message.attachment.name
                )
            )

        except (FileNotFoundError, OSError, ValueError):
            return Response(
                {
                    'error': 'Attachment file could not be found.'
                },
                status=status.HTTP_404_NOT_FOUND
            )

class MessageReadStatusAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, message_id):
        user = request.user

        # Staff-only access
        if not is_staff_user(user):
            return Response(
                {'error': 'Only staff members can view read status.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Get active message from non-completed project
        message = get_object_or_404(
            Message.objects.select_related('project'),
            id=message_id,
            is_active=True,
            project__status__in=[
                'planning',
                'ongoing',
                'on_hold',
                'cancelled'
            ]
        )

        project = message.project

        # Check chat access
        is_admin = user.roles.filter(name='Admin').exists()

        is_project_manager = ProjectAssignment.objects.filter(
            project=project,
            user=user,
            role__name='Project Manager',
            is_active=True
        ).exists()

        has_chat_access = ProjectChatAccess.objects.filter(
            project=project,
            user=user,
            is_active=True
        ).exists()

        if not (is_admin or is_project_manager or has_chat_access):
            return Response(
                {'error': 'You do not have access to this project chat.'},
                status=status.HTTP_403_FORBIDDEN
            )

        read_statuses = MessageRead.objects.filter(
            message=message
        ).select_related('user').order_by('user__username')

        serializer = MessageReadSerializer(
            read_statuses,
            many=True
        )

        return Response(
            {
                'message_id': message.id,
                'project_name': project.name,
                'count': read_statuses.count(),
                'results': serializer.data
            },
            status=status.HTTP_200_OK
        )



class ProjectChatAccessListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, project_id):
        user = request.user

        # Admin-only access
        if not user.roles.filter(name='Admin').exists():
            return Response(
                {'error': 'Only Admin can view chat access members.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Completed projects cannot be accessed
        project = get_object_or_404(
            Project.objects.exclude(status='completed'),
            id=project_id
        )

        chat_accesses = ProjectChatAccess.objects.filter(
            project=project,
            is_active=True
        ).select_related(
            'user',
            'granted_by'
        ).order_by(
            'user__username'
        )

        serializer = ProjectChatAccessSerializer(
            chat_accesses,
            many=True
        )

        return Response(
            {
                'project_id': project.id,
                'project_name': project.name,
                'count': chat_accesses.count(),
                'results': serializer.data
            },
            status=status.HTTP_200_OK
        )


class GrantProjectChatAccessAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, project_id):
        user = request.user

        # Admin-only access
        if not user.roles.filter(name='Admin').exists():
            return Response(
                {'error': 'Only Admin can grant chat access.'},
                status=status.HTTP_403_FORBIDDEN
            )

        project = get_object_or_404(
            Project.objects.exclude(status='completed'),
            id=project_id
        )

        staff_id = request.data.get('user')

        if not staff_id:
            return Response(
                {'error': 'Staff user ID is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        User = get_user_model()

        available_staff = User.objects.filter(
            is_active=True,
            roles__name__in=STAFF_ROLES
        ).exclude(
            roles__name='Admin'
        ).distinct()

        staff = available_staff.filter(
            id=staff_id
        ).first()

        if not staff:
            return Response(
                {'error': 'Invalid staff member.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        access, created = ProjectChatAccess.objects.get_or_create(
            project=project,
            user=staff,
            defaults={
                'granted_by': user,
                'is_active': True,
            }
        )

        if created:
            message = 'Chat access granted successfully.'

        elif access.is_active:
            message = 'This staff member already has chat access.'

        else:
            access.is_active = True
            access.granted_by = user
            access.granted_at = timezone.now()
            access.save(
                update_fields=[
                    'is_active',
                    'granted_by',
                    'granted_at'
                ]
            )
            message = 'Chat access restored successfully.'

        serializer = ProjectChatAccessSerializer(access)

        return Response(
            {
                'message': message,
                'data': serializer.data
            },
            status=status.HTTP_201_CREATED
        )

class RevokeProjectChatAccessAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, project_id, user_id):
        user = request.user

        # Admin only
        if not user.roles.filter(name='Admin').exists():
            return Response(
                {'error': 'Only Admin can revoke chat access.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Completed projects are not accessible
        project = get_object_or_404(
            Project.objects.exclude(status='completed'),
            id=project_id
        )

        # Find active chat access
        access = get_object_or_404(
            ProjectChatAccess,
            project=project,
            user_id=user_id,
            is_active=True
        )

        # Admin access cannot be revoked
        if access.user.roles.filter(name='Admin').exists():
            return Response(
                {'error': 'Admin chat access cannot be revoked.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Revoke access
        access.is_active = False
        access.save(update_fields=['is_active'])

        return Response(
            {
                'message': 'Chat access revoked successfully.',
                'data': ProjectChatAccessSerializer(access).data
            },
            status=status.HTTP_200_OK
        )



class IssueListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):

        user = request.user

        # Staff users only
        if not is_staff_user(user):
            return Response(
                {'error': 'Staff access only.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Permission check
        if 'manage_issues' not in get_user_permissions(user):
            return Response(
                {'error': 'You do not have permission to view issues.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Completed projects must not be accessible
        active_projects = Project.objects.exclude(
            status='completed'
        )

        is_admin = user.roles.filter(
            name='Admin'
        ).exists()

        if is_admin:
            accessible_projects = active_projects

        else:
            assigned_project_ids = ProjectAssignment.objects.filter(
                user=user,
                is_active=True,
                project__status__in=[
                    'planning',
                    'ongoing',
                    'on_hold',
                    'cancelled',
                ]
            ).values_list(
                'project_id',
                flat=True
            )

            accessible_projects = active_projects.filter(
                id__in=assigned_project_ids
            )

        # Get accessible project issues
        issues = Issue.objects.filter(
            project__in=accessible_projects
        ).select_related(
            'project',
            'stage',
            'reported_by',
            'assigned_to'
        ).order_by('-created_at')

        # Optional filters
        project_id = request.query_params.get('project')
        issue_status = request.query_params.get('status')
        priority = request.query_params.get('priority')
        issue_type = request.query_params.get('issue_type')

        if project_id:
            issues = issues.filter(project_id=project_id)

        if issue_status:
            issues = issues.filter(status=issue_status)

        if priority:
            issues = issues.filter(priority=priority)

        if issue_type:
            issues = issues.filter(issue_type=issue_type)

        serializer = IssueSerializer(
            issues,
            many=True,
            context={'request': request}
        )

        return Response(
            {
                'count': issues.count(),
                'results': serializer.data
            },
            status=status.HTTP_200_OK
        )




class IssueCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, project_id):

        user = request.user

        # Staff users only
        if not is_staff_user(user):
            return Response(
                {'error': 'Staff access only.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Permission check
        if 'manage_issues' not in get_user_permissions(user):
            return Response(
                {'error': 'You do not have permission to create issues.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Completed projects are not allowed
        project = get_object_or_404(
            Project.objects.exclude(status='completed'),
            id=project_id
        )

        is_admin = user.roles.filter(name='Admin').exists()

        # Project assignment check
        if not is_admin:

            assigned = ProjectAssignment.objects.filter(
                user=user,
                project=project,
                is_active=True
            ).exists()

            if not assigned:
                return Response(
                    {'error': 'You do not have access to this project.'},
                    status=status.HTTP_403_FORBIDDEN
                )

        serializer = IssueSerializer(
            data=request.data,
            context={'request': request}
        )

        if serializer.is_valid():

            stage = serializer.validated_data.get('stage')
            assigned_to = serializer.validated_data.get('assigned_to')

            # Validate stage belongs to selected project
            if stage and stage.project_id != project.id:
                return Response(
                    {'stage': 'Selected stage does not belong to this project.'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Validate assigned staff
            if assigned_to:

                allowed_roles = [
                    'Admin',
                    'Architect',
                    'Civil Engineer',
                    'Project Manager',
                    'Site Manager',
                    'Site Engineer',
                    'Accountant',
                    'Employee',
                ]

                valid_assignee = (
                    assigned_to.is_active
                    and assigned_to.roles.filter(
                        name__in=allowed_roles
                    ).exists()
                )

                if not valid_assignee:
                    return Response(
                        {'assigned_to': 'Invalid staff member.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

            issue = serializer.save(
                project=project,
                reported_by=user,
                status='open'
            )

            # Activity log
            log_activity(
                user=user,
                action='create',
                description=(
                    f'Created issue: {issue.title} '
                    f'in project {project.name}'
                ),
                project=project,
                request=request
            )

            return Response(
                {
                    'message': 'Issue created successfully.',
                    'data': IssueSerializer(
                        issue,
                        context={'request': request}
                    ).data
                },
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )



class IssueDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, issue_id):

        user = request.user

        if not is_staff_user(user):
            return Response(
                {'error': 'Staff access only.'},
                status=status.HTTP_403_FORBIDDEN
            )

        if 'manage_issues' not in get_user_permissions(user):
            return Response(
                {'error': 'You do not have permission to view issues.'},
                status=status.HTTP_403_FORBIDDEN
            )

        issue = get_object_or_404(
            Issue.objects.select_related(
                'project',
                'stage',
                'reported_by',
                'assigned_to'
            ).exclude(
                project__status='completed'
            ),
            id=issue_id
        )

        is_admin = user.roles.filter(name='Admin').exists()

        if not is_admin:

            assigned = ProjectAssignment.objects.filter(
                user=user,
                project=issue.project,
                is_active=True
            ).exists()

            if not assigned:
                return Response(
                    {'error': 'You do not have access to this project.'},
                    status=status.HTTP_403_FORBIDDEN
                )

        serializer = IssueSerializer(
            issue,
            context={'request': request}
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )



class IssueUpdateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, issue_id):
        return self.update_issue(request, issue_id)

    def patch(self, request, issue_id):
        return self.update_issue(request, issue_id)

    def update_issue(self, request, issue_id):

        user = request.user

        # Staff users only
        if not is_staff_user(user):
            return Response(
                {'error': 'Staff access only.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Permission check
        if 'manage_issues' not in get_user_permissions(user):
            return Response(
                {'error': 'You do not have permission to update issues.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Get issue from non-completed projects
        issue = get_object_or_404(
            Issue.objects.select_related('project'),
            id=issue_id,
            project__status__in=[
                'planning',
                'ongoing',
                'on_hold',
                'cancelled',
            ]
        )

        project = issue.project

        is_admin = user.roles.filter(name='Admin').exists()

        # Project assignment check
        if not is_admin:

            assigned = ProjectAssignment.objects.filter(
                user=user,
                project=project,
                is_active=True
            ).exists()

            if not assigned:
                return Response(
                    {'error': 'You do not have access to this project.'},
                    status=status.HTTP_403_FORBIDDEN
                )

        # Only fields available in the existing IssueForm
        allowed_fields = {
            'title',
            'description',
            'issue_type',
            'priority',
            'stage',
            'assigned_to',
            'due_date',
        }

        invalid_fields = set(request.data.keys()) - allowed_fields

        if invalid_fields:
            return Response(
                {
                    'error': 'These fields cannot be updated here.',
                    'fields': list(invalid_fields)
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        old_assigned_to_id = issue.assigned_to_id

        serializer = IssueSerializer(
            issue,
            data=request.data,
            partial=True
        )

        if serializer.is_valid():

            stage = serializer.validated_data.get(
                'stage',
                issue.stage
            )

            assigned_to = serializer.validated_data.get(
                'assigned_to',
                issue.assigned_to
            )

            # Validate stage belongs to the same project
            if stage and stage.project_id != project.id:
                return Response(
                    {
                        'stage': 'Selected stage does not belong to this project.'
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Validate assigned staff
            if assigned_to:

                allowed_roles = [
                    'Admin',
                    'Architect',
                    'Civil Engineer',
                    'Project Manager',
                    'Site Manager',
                    'Site Engineer',
                    'Accountant',
                    'Employee',
                ]

                valid_assignee = (
                    assigned_to.is_active
                    and assigned_to.roles.filter(
                        name__in=allowed_roles
                    ).exists()
                )

                if not valid_assignee:
                    return Response(
                        {'assigned_to': 'Invalid staff member.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

            issue = serializer.save()

            # Activity log only when data changes
            if serializer.validated_data:

                log_activity(
                    user=user,
                    action='update',
                    description=(
                        f'Updated issue: {issue.title} '
                        f'in project {project.name}'
                    ),
                    project=project,
                    request=request
                )

                # Assignment change activity log
                if old_assigned_to_id != issue.assigned_to_id:

                    assigned_name = (
                        issue.assigned_to.username
                        if issue.assigned_to
                        else 'Unassigned'
                    )

                    log_activity(
                        user=user,
                        action='assign',
                        description=(
                            f'Changed issue assignment for '
                            f'{issue.title} to {assigned_name} '
                            f'in project {project.name}'
                        ),
                        project=project,
                        request=request
                    )

            return Response(
                {
                    'message': 'Issue updated successfully.',
                    'data': IssueSerializer(issue).data
                },
                status=status.HTTP_200_OK
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )




class IssueStatusUpdateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, issue_id):

        user = request.user

        # Staff access
        if not is_staff_user(user):
            return Response(
                {'error': 'Staff access only.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Permission check
        if 'manage_issues' not in get_user_permissions(user):
            return Response(
                {'error': 'You do not have permission to update issues.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Get issue from non-completed project
        issue = get_object_or_404(
            Issue.objects.select_related('project'),
            id=issue_id,
            project__status__in=[
                'planning',
                'ongoing',
                'on_hold',
                'cancelled',
            ]
        )

        project = issue.project

        is_admin = user.roles.filter(name='Admin').exists()

        # Project assignment check
        if not is_admin:
            assigned = ProjectAssignment.objects.filter(
                user=user,
                project=project,
                is_active=True
            ).exists()

            if not assigned:
                return Response(
                    {'error': 'You do not have access to this project.'},
                    status=status.HTTP_403_FORBIDDEN
                )

        # Validate input
        serializer = IssueUpdateSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        new_status = serializer.validated_data['status']
        remarks = serializer.validated_data['remarks']

        # Update issue status
        issue.status = new_status

        if new_status == 'resolved':
            if issue.resolved_at is None:
                issue.resolved_at = timezone.now()
        else:
            issue.resolved_at = None

        issue.save()

        # Save status history
        update = serializer.save(
            issue=issue,
            updated_by=user,
            update_date=timezone.localdate()
        )

        return Response(
            {
                'message': 'Issue status updated successfully.',
                'issue': IssueSerializer(issue).data,
                'history': IssueUpdateSerializer(update).data
            },
            status=status.HTTP_200_OK
        )



class IssueHistoryAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, issue_id):

        user = request.user

        # Staff access
        if not is_staff_user(user):
            return Response(
                {'error': 'Staff access only.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Permission check
        if 'manage_issues' not in get_user_permissions(user):
            return Response(
                {'error': 'You do not have permission to view issue history.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Get issue from non-completed project
        issue = get_object_or_404(
            Issue.objects.select_related('project'),
            id=issue_id,
            project__status__in=[
                'planning',
                'ongoing',
                'on_hold',
                'cancelled',
            ]
        )

        project = issue.project

        is_admin = user.roles.filter(name='Admin').exists()

        # Project assignment check
        if not is_admin:
            assigned = ProjectAssignment.objects.filter(
                user=user,
                project=project,
                is_active=True
            ).exists()

            if not assigned:
                return Response(
                    {'error': 'You do not have access to this project.'},
                    status=status.HTTP_403_FORBIDDEN
                )

        # Get issue history
        history = IssueUpdate.objects.filter(
            issue=issue
        ).select_related(
            'updated_by'
        ).order_by('-created_at')

        serializer = IssueUpdateSerializer(
            history,
            many=True
        )

        return Response(
            {
                'issue_id': issue.id,
                'issue_title': issue.title,
                'count': history.count(),
                'results': serializer.data
            },
            status=status.HTTP_200_OK
        )



class IssueDeleteAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, issue_id):

        user = request.user

        # Staff users only
        if not is_staff_user(user):
            return Response(
                {'error': 'Staff access only.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Permission check
        if 'manage_issues' not in get_user_permissions(user):
            return Response(
                {'error': 'You do not have permission to delete issues.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Get issue from non-completed projects
        issue = get_object_or_404(
            Issue.objects.select_related('project'),
            id=issue_id,
            project__status__in=[
                'planning',
                'ongoing',
                'on_hold',
                'cancelled',
            ]
        )

        project = issue.project

        is_admin = user.roles.filter(name='Admin').exists()

        # Project assignment check
        if not is_admin:

            assigned = ProjectAssignment.objects.filter(
                user=user,
                project=project,
                is_active=True
            ).exists()

            if not assigned:
                return Response(
                    {'error': 'You do not have access to this project.'},
                    status=status.HTTP_403_FORBIDDEN
                )

        issue_title = issue.title

        # Activity log before deletion
        log_activity(
            user=user,
            action='delete',
            description=(
                f'Deleted issue: {issue_title} '
                f'in project {project.name}'
            ),
            project=project,
            request=request
        )

        issue.delete()

        return Response(
            {
                'message': 'Issue deleted successfully.'
            },
            status=status.HTTP_200_OK
        )




class ResourceListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):

        user = request.user

        # Staff access
        if not is_staff_user(user):
            return Response(
                {'error': 'Staff access only.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Permission check
        if 'manage_resources' not in get_user_permissions(user):
            return Response(
                {'error': 'You do not have permission to view resources.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Exclude completed projects
        active_projects = Project.objects.exclude(
            status='completed'
        )

        is_admin = user.roles.filter(name='Admin').exists()

        # Project access
        if is_admin:
            resources = Resource.objects.filter(
                project__in=active_projects
            )
        else:
            assigned_project_ids = ProjectAssignment.objects.filter(
                user=user,
                is_active=True,
                project__status__in=[
                    'planning',
                    'ongoing',
                    'on_hold',
                    'cancelled',
                ]
            ).values_list(
                'project_id',
                flat=True
            )

            resources = Resource.objects.filter(
                project_id__in=assigned_project_ids
            )

        resources = resources.select_related(
            'project'
        ).order_by('-created_at')

        # Optional project filter
        project_id = request.query_params.get('project')

        if project_id:
            resources = resources.filter(
                project_id=project_id
            )

        # Optional resource type filter
        resource_type = request.query_params.get('resource_type')

        if resource_type:
            resources = resources.filter(
                resource_type=resource_type
            )

        # Optional search
        search = request.query_params.get('search')

        if search:
            resources = resources.filter(
                Q(name__icontains=search) |
                Q(description__icontains=search) |
                Q(supplier__icontains=search)
            )

        serializer = ResourceSerializer(
            resources,
            many=True
        )

        return Response(
            {
                'count': resources.count(),
                'results': serializer.data
            },
            status=status.HTTP_200_OK
        )




class ResourceCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, project_id):
        user = request.user

        # Staff access check
        if not is_staff_user(user):
            return Response(
                {'error': 'Staff access only.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Permission check
        if 'manage_resources' not in get_user_permissions(user):
            return Response(
                {'error': 'You do not have permission to manage resources.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Completed projects are excluded for everyone
        is_admin = user.roles.filter(name='Admin').exists()

        if is_admin:
            project = get_object_or_404(
                Project.objects.exclude(status='completed'),
                id=project_id
            )
        else:
            assigned_project_ids = ProjectAssignment.objects.filter(
                user=user,
                is_active=True,
                project__status__in=[
                    'planning',
                    'ongoing',
                    'on_hold',
                    'cancelled',
                ]
            ).values_list('project_id', flat=True)

            project = get_object_or_404(
                Project,
                id=project_id,
                id__in=assigned_project_ids
            )

        # Validate and create resource
        serializer = ResourceSerializer(data=request.data)

        if serializer.is_valid():
            resource = serializer.save(project=project)

            return Response(
                ResourceSerializer(resource).data,
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


class ResourceDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, resource_id):

        user = request.user

        # Staff access
        if not is_staff_user(user):
            return Response(
                {'error': 'Staff access only.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Permission check
        if 'manage_resources' not in get_user_permissions(user):
            return Response(
                {'error': 'You do not have permission to view resources.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # Get resource from accessible projects
        is_admin = user.roles.filter(name='Admin').exists()

        if is_admin:
            resources = Resource.objects.filter(
                project__status__in=[
                    'planning',
                    'ongoing',
                    'on_hold',
                    'cancelled',
                ]
            )
        else:
            assigned_project_ids = ProjectAssignment.objects.filter(
                user=user,
                is_active=True,
                project__status__in=[
                    'planning',
                    'ongoing',
                    'on_hold',
                    'cancelled',
                ]
            ).values_list('project_id', flat=True)

            resources = Resource.objects.filter(
                project_id__in=assigned_project_ids
            )

        resource = get_object_or_404(
            resources.select_related('project'),
            id=resource_id
        )

        serializer = ResourceSerializer(resource)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )



class ResourceUpdateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, resource_id):
        user = request.user

        if not is_staff_user(user):
            return Response(
                {'error': 'Staff access only.'},
                status=status.HTTP_403_FORBIDDEN
            )

        if 'manage_resources' not in get_user_permissions(user):
            return Response(
                {'error': 'You do not have permission to manage resources.'},
                status=status.HTTP_403_FORBIDDEN
            )

        is_admin = user.roles.filter(name='Admin').exists()

        if is_admin:
            resources = Resource.objects.filter(
                project__status__in=[
                    'planning',
                    'ongoing',
                    'on_hold',
                    'cancelled',
                ]
            )
        else:
            assigned_project_ids = ProjectAssignment.objects.filter(
                user=user,
                is_active=True,
                project__status__in=[
                    'planning',
                    'ongoing',
                    'on_hold',
                    'cancelled',
                ]
            ).values_list('project_id', flat=True)

            resources = Resource.objects.filter(
                project_id__in=assigned_project_ids
            )

        resource = get_object_or_404(
            resources.select_related('project'),
            id=resource_id
        )

        serializer = ResourceUpdateSerializer(
            resource,
            data=request.data,
            partial=True
        )

        if serializer.is_valid():
            updated_resource = serializer.save()

            return Response(
                ResourceUpdateSerializer(updated_resource).data,
                status=status.HTTP_200_OK
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )



class ResourceDeleteAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, resource_id):
        user = request.user

        if not is_staff_user(user):
            return Response(
                {'error': 'Staff access only.'},
                status=status.HTTP_403_FORBIDDEN
            )

        if 'manage_resources' not in get_user_permissions(user):
            return Response(
                {'error': 'You do not have permission to manage resources.'},
                status=status.HTTP_403_FORBIDDEN
            )

        is_admin = user.roles.filter(name='Admin').exists()

        if not is_admin:
            return Response(
                {'error': 'Only Admin can delete resources.'},
                status=status.HTTP_403_FORBIDDEN
            )

        resources = Resource.objects.filter(
            project__status__in=[
                'planning',
                'ongoing',
                'on_hold',
                'cancelled',
            ]
        )

        resource = get_object_or_404(
            resources.select_related('project'),
            id=resource_id
        )

        if resource.transactions.exists():
            return Response(
                {
                    'error': (
                        'This resource cannot be deleted because '
                        'it has transaction records.'
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        resource.delete()

        return Response(
            {'message': 'Resource deleted successfully.'},
            status=status.HTTP_200_OK
        )



class ResourceTransactionCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, resource_id):
        user = request.user

        if not is_staff_user(user):
            return Response(
                {'error': 'Staff access only.'},
                status=status.HTTP_403_FORBIDDEN
            )

        if 'manage_resources' not in get_user_permissions(user):
            return Response(
                {'error': 'You do not have permission to manage resources.'},
                status=status.HTTP_403_FORBIDDEN
            )

        is_admin = user.roles.filter(name='Admin').exists()

        if is_admin:
            resources = Resource.objects.filter(
                project__status__in=[
                    'planning',
                    'ongoing',
                    'on_hold',
                    'cancelled',
                ]
            )
        else:
            assigned_project_ids = ProjectAssignment.objects.filter(
                user=user,
                is_active=True,
                project__status__in=[
                    'planning',
                    'ongoing',
                    'on_hold',
                    'cancelled',
                ]
            ).values_list('project_id', flat=True)

            resources = Resource.objects.filter(
                project_id__in=assigned_project_ids
            )

        resource = get_object_or_404(
            resources.select_related('project'),
            id=resource_id
        )

        serializer = ResourceTransactionSerializer(
            data=request.data
        )

        if serializer.is_valid():
            try:
                resource_transaction = serializer.save(
                    resource=resource,
                    created_by=user
                )

                return Response(
                    ResourceTransactionSerializer(
                        resource_transaction
                    ).data,
                    status=status.HTTP_201_CREATED
                )

            except ValidationError as error:
                return Response(
                    {'error': error.messages},
                    status=status.HTTP_400_BAD_REQUEST
                )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )




class ResourceTransactionHistoryAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, resource_id):
        user = request.user

        if not is_staff_user(user):
            return Response(
                {'error': 'Staff access only.'},
                status=status.HTTP_403_FORBIDDEN
            )

        if 'manage_resources' not in get_user_permissions(user):
            return Response(
                {'error': 'You do not have permission to manage resources.'},
                status=status.HTTP_403_FORBIDDEN
            )

        is_admin = user.roles.filter(name='Admin').exists()

        if is_admin:
            resources = Resource.objects.filter(
                project__status__in=[
                    'planning',
                    'ongoing',
                    'on_hold',
                    'cancelled',
                ]
            )
        else:
            assigned_project_ids = ProjectAssignment.objects.filter(
                user=user,
                is_active=True,
                project__status__in=[
                    'planning',
                    'ongoing',
                    'on_hold',
                    'cancelled',
                ]
            ).values_list('project_id', flat=True)

            resources = Resource.objects.filter(
                project_id__in=assigned_project_ids
            )

        resource = get_object_or_404(
            resources,
            id=resource_id
        )

        transactions = ResourceTransaction.objects.filter(
            resource=resource
        ).select_related(
            'resource',
            'created_by'
        ).order_by(
            '-transaction_date',
            '-created_at',
            '-id'
        )

        serializer = ResourceTransactionSerializer(
            transactions,
            many=True
        )

        return Response(
            {
                'resource_id': resource.id,
                'resource_name': resource.name,
                'count': transactions.count(),
                'results': serializer.data,
            },
            status=status.HTTP_200_OK
        )



class ResourceTransactionUpdateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, transaction_id):
        user = request.user

        if not is_staff_user(user):
            return Response(
                {'error': 'Staff access only.'},
                status=status.HTTP_403_FORBIDDEN
            )

        if 'manage_resources' not in get_user_permissions(user):
            return Response(
                {'error': 'You do not have permission to manage resources.'},
                status=status.HTTP_403_FORBIDDEN
            )

        is_admin = user.roles.filter(name='Admin').exists()

        if not is_admin:
            return Response(
                {'error': 'Only Admin can edit resource transactions.'},
                status=status.HTTP_403_FORBIDDEN
            )

        active_resources = Resource.objects.filter(
            project__status__in=[
                'planning',
                'ongoing',
                'on_hold',
                'cancelled',
            ]
        )

        resource_transaction = get_object_or_404(
            ResourceTransaction.objects.filter(
                resource__in=active_resources
            ).select_related('resource'),
            id=transaction_id
        )

        if not resource_transaction.affects_stock:
            return Response(
                {
                    'error': (
                        'Historical transactions cannot be edited.'
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = ResourceTransactionSerializer(
            resource_transaction,
            data=request.data,
            partial=True
        )

        if serializer.is_valid():
            try:
                updated_transaction = serializer.save()

                return Response(
                    ResourceTransactionSerializer(
                        updated_transaction
                    ).data,
                    status=status.HTTP_200_OK
                )

            except ValidationError as error:
                return Response(
                    {'error': error.messages},
                    status=status.HTTP_400_BAD_REQUEST
                )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


class ResourceTransactionDeleteAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, transaction_id):
        user = request.user

        if not is_staff_user(user):
            return Response(
                {'error': 'Staff access only.'},
                status=status.HTTP_403_FORBIDDEN
            )

        if 'manage_resources' not in get_user_permissions(user):
            return Response(
                {'error': 'You do not have permission to manage resources.'},
                status=status.HTTP_403_FORBIDDEN
            )

        is_admin = user.roles.filter(name='Admin').exists()

        if not is_admin:
            return Response(
                {'error': 'Only Admin can delete resource transactions.'},
                status=status.HTTP_403_FORBIDDEN
            )

        active_resources = Resource.objects.filter(
            project__status__in=[
                'planning',
                'ongoing',
                'on_hold',
                'cancelled',
            ]
        )

        resource_transaction = get_object_or_404(
            ResourceTransaction.objects.filter(
                resource__in=active_resources
            ).select_related('resource'),
            id=transaction_id
        )

        if not resource_transaction.affects_stock:
            return Response(
                {'error': 'Historical transactions cannot be deleted.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            resource_transaction.delete()

            return Response(
                {'message': 'Resource transaction deleted successfully.'},
                status=status.HTTP_200_OK
            )

        except ValidationError as error:
            return Response(
                {'error': error.messages},
                status=status.HTTP_400_BAD_REQUEST
            )



# --------------------------------------------------
# COMMON BILLING ACCESS
# --------------------------------------------------

def check_billing_project_access(request, project_id, allow_client=False):

    user = request.user

    is_admin = user.roles.filter(name='Admin').exists()
    permissions = get_user_permissions(user)

    # Client read-only access
    if allow_client and not is_admin and 'manage_billing' not in permissions:

        client_profile = getattr(user, 'client_profile', None)

        if (
            not user.is_active
            or client_profile is None
            or not client_profile.is_active
            or client_profile.access_status != 'approved'
        ):
            return None, Response(
                {'error': 'You do not have permission to view billing.'},
                status=status.HTTP_403_FORBIDDEN
            )

        project = get_object_or_404(
            Project.objects.filter(client=client_profile),
            pk=project_id
        )

        return project, None

    # Existing Admin / Staff access
    if not is_admin and 'manage_billing' not in permissions:
        return None, Response(
            {'error': 'You do not have permission to manage billing.'},
            status=status.HTTP_403_FORBIDDEN
        )

    project = get_object_or_404(
        Project.objects.exclude(status='completed'),
        pk=project_id
    )

    if not is_admin:

        has_assignment = ProjectAssignment.objects.filter(
            user=user,
            project=project,
            is_active=True
        ).exists()

        if not has_assignment:
            return None, Response(
                {'error': 'You are not assigned to this project.'},
                status=status.HTTP_403_FORBIDDEN
            )

    return project, None


def get_accessible_invoices(request):

    user = request.user

    is_admin = user.roles.filter(name='Admin').exists()
    permissions = get_user_permissions(user)

    # Admin access
    if is_admin:
        invoices = Invoice.objects.exclude(
            project__status='completed'
        )

    # Staff access
    elif 'manage_billing' in permissions:

        invoices = Invoice.objects.exclude(
            project__status='completed'
        )

        assigned_project_ids = ProjectAssignment.objects.filter(
            user=user,
            is_active=True
        ).values_list(
            'project_id',
            flat=True
        ).distinct()

        invoices = invoices.filter(
            project_id__in=assigned_project_ids
        )

    # Client read access
    else:

        client_profile = getattr(user, 'client_profile', None)

        if (
            not user.is_active
            or client_profile is None
            or not client_profile.is_active
            or client_profile.access_status != 'approved'
        ):
            return None, Response(
                {'error': 'You do not have permission to view invoices.'},
                status=status.HTTP_403_FORBIDDEN
            )

        invoices = Invoice.objects.filter(
            project__client=client_profile
        )

    return invoices.select_related(
        'project',
        'client',
        'client__user',
        'created_by'
    ).prefetch_related(
        'items',
        'payments'
    ), None


def recalculate_invoice_totals(invoice):

    subtotal = invoice.items.aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0.00')

    total_paid = invoice.payments.aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0.00')

    invoice.subtotal = subtotal
    invoice.amount_paid = total_paid
    invoice.save()

    return invoice


def can_manage_payments(user):

    return (
        user.roles.filter(name='Admin').exists()
        or user.roles.filter(name='Accountant').exists()
    )


def can_manage_invoice_records(user):

    return (
        user.roles.filter(name='Admin').exists()
        or 'manage_billing' in get_user_permissions(user)
    )


# --------------------------------------------------
# INVOICE LIST API
# GET /api/invoices/
# --------------------------------------------------

class InvoiceListAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        invoices, error = get_accessible_invoices(request)

        if error:
            return error

        project_id = request.query_params.get('project')
        invoice_status = request.query_params.get('status')

        if project_id:
            invoices = invoices.filter(
                project_id=project_id
            )

        if invoice_status:
            invoices = invoices.filter(
                status=invoice_status
            )

        invoices = invoices.order_by('-created_at')

        serializer = InvoiceSerializer(
            invoices,
            many=True,
            context={'request': request}
        )

        return Response({
            'count': invoices.count(),
            'results': serializer.data
        }, status=status.HTTP_200_OK)


# --------------------------------------------------
# INVOICE CREATE API
# POST /api/projects/<project_id>/invoices/
# --------------------------------------------------

class InvoiceCreateAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, project_id):

        project, error = check_billing_project_access(
            request,
            project_id
        )

        if error:
            return error

        serializer = InvoiceSerializer(
            data=request.data,
            context={'request': request}
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        items_data = request.data.get('items', [])

        if not isinstance(items_data, list):
            return Response(
                {'items': 'Items must be a list.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        item_serializer = InvoiceItemSerializer(
            data=items_data,
            many=True
        )

        if not item_serializer.is_valid():
            return Response(
                {'items': item_serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            with transaction.atomic():

                invoice = serializer.save(
                    project=project,
                    client=project.client,
                    created_by=request.user
                )

                for item_data in item_serializer.validated_data:

                    InvoiceItem.objects.create(
                        invoice=invoice,
                        **item_data
                    )

                recalculate_invoice_totals(invoice)

        except Exception as error:
            return Response(
                {'error': str(error)},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response({
            'message': 'Invoice created successfully.',
            'invoice': InvoiceSerializer(invoice).data
        }, status=status.HTTP_201_CREATED)


# --------------------------------------------------
# INVOICE DETAIL / UPDATE / DELETE API
# GET    /api/invoices/<invoice_id>/
# PUT    /api/invoices/<invoice_id>/
# PATCH  /api/invoices/<invoice_id>/
# DELETE /api/invoices/<invoice_id>/
# --------------------------------------------------

class InvoiceDetailAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get_invoice(self, request, invoice_id):

        invoices, error = get_accessible_invoices(request)

        if error:
            return None, error

        invoice = get_object_or_404(
            invoices,
            pk=invoice_id
        )

        return invoice, None

    def get(self, request, invoice_id):

        invoice, error = self.get_invoice(
            request,
            invoice_id
        )

        if error:
            return error

        serializer = InvoiceSerializer(
            invoice,
            context={'request': request}
        )

        return Response(serializer.data)

    def put(self, request, invoice_id):

        return self.update_invoice(
            request,
            invoice_id,
            partial=False
        )

    def patch(self, request, invoice_id):

        return self.update_invoice(
            request,
            invoice_id,
            partial=True
            )

    def update_invoice(self, request, invoice_id, partial):

        if not can_manage_invoice_records(request.user):
            return Response(
                {'error': 'You do not have permission to update invoices.'},
                status=status.HTTP_403_FORBIDDEN
            )

        invoice, error = self.get_invoice(
            request,
            invoice_id
        )

        if error:
            return error

        serializer = InvoiceSerializer(
            invoice,
            data=request.data,
            partial=partial,
            context={'request': request}
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        new_tax = serializer.validated_data.get(
            'tax_percentage',
            invoice.tax_percentage
        )

        new_discount = serializer.validated_data.get(
            'discount',
            invoice.discount
        )

        new_total = (
            invoice.subtotal
            + (invoice.subtotal * new_tax / Decimal('100'))
            - new_discount
        )

        if new_total < invoice.amount_paid:
            return Response(
                {
                    'error': (
                        'Invoice total cannot be less than '
                        'the amount already paid.'
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        updated_invoice = serializer.save()

        return Response({
            'message': 'Invoice updated successfully.',
            'invoice': InvoiceSerializer(updated_invoice).data
        })

    def delete(self, request, invoice_id):

        invoice, error = self.get_invoice(
            request,
            invoice_id
        )

        if error:
            return error

        if not request.user.roles.filter(name='Admin').exists():
            return Response(
                {'error': 'Only Admin can delete invoices.'},
                status=status.HTTP_403_FORBIDDEN
            )

        if invoice.payments.exists():
            return Response(
                {
                    'error': (
                        'This invoice has payment records. '
                        'It cannot be deleted.'
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        invoice.delete()

        return Response(
            {'message': 'Invoice deleted successfully.'},
            status=status.HTTP_200_OK
        )


# --------------------------------------------------
# INVOICE ITEM LIST / CREATE API
# GET  /api/invoices/<invoice_id>/items/
# POST /api/invoices/<invoice_id>/items/
# --------------------------------------------------

class InvoiceItemListCreateAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get_invoice(self, request, invoice_id):

        invoices, error = get_accessible_invoices(request)

        if error:
            return None, error

        invoice = get_object_or_404(
            invoices,
            pk=invoice_id
        )

        return invoice, None

    def get(self, request, invoice_id):

        invoice, error = self.get_invoice(
            request,
            invoice_id
        )

        if error:
            return error

        items = invoice.items.all()

        serializer = InvoiceItemSerializer(
            items,
            many=True
        )

        return Response({
            'invoice_id': invoice.id,
            'count': items.count(),
            'results': serializer.data
        })

    def post(self, request, invoice_id):
        if not can_manage_invoice_records(request.user):
            return Response(
                {'error': 'You do not have permission to add invoice items.'},
                status=status.HTTP_403_FORBIDDEN
            )



        invoice, error = self.get_invoice(
            request,
            invoice_id
        )

        if error:
            return error

        serializer = InvoiceItemSerializer(
            data=request.data
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            with transaction.atomic():

                invoice = Invoice.objects.select_for_update().get(
                    pk=invoice.id
                )

                if invoice.payments.exists():
                    return Response(
                        {
                            'error': (
                                'Invoice items cannot be changed '
                                'after payments have been recorded.'
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST
                    )

                item = serializer.save(invoice=invoice)

                recalculate_invoice_totals(invoice)

        except Exception as error:
            return Response(
                {'error': str(error)},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response({
            'message': 'Invoice item created successfully.',
            'item': InvoiceItemSerializer(item).data
        }, status=status.HTTP_201_CREATED)


# --------------------------------------------------
# INVOICE ITEM UPDATE / DELETE API
# PUT / PATCH / DELETE
# --------------------------------------------------

class InvoiceItemDetailAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get_item(self, request, item_id):

        invoices, error = get_accessible_invoices(request)

        if error:
            return None, error

        item = get_object_or_404(
            InvoiceItem.objects.filter(
                invoice__in=invoices
            ),
            pk=item_id
        )

        return item, None

    def put(self, request, item_id):

        return self.update_item(
            request,
            item_id,
            partial=False
        )

    def patch(self, request, item_id):

        return self.update_item(
            request,
            item_id,
            partial=True
        )

    def update_item(self, request, item_id, partial):
        if not can_manage_invoice_records(request.user):
            return Response(
                {'error': 'You do not have permission to update invoice items.'},
                status=status.HTTP_403_FORBIDDEN
            )

        item, error = self.get_item(
            request,
            item_id
        )

        if error:
            return error

        invoice = item.invoice

        if invoice.payments.exists():
            return Response(
                {'error': 'Cannot edit items after payments are recorded.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = InvoiceItemSerializer(
            item,
            data=request.data,
            partial=partial
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            with transaction.atomic():

                item = serializer.save()

                recalculate_invoice_totals(invoice)

        except Exception as error:
            return Response(
                {'error': str(error)},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response({
            'message': 'Invoice item updated successfully.',
            'item': InvoiceItemSerializer(item).data
        })

    def delete(self, request, item_id):

        if not can_manage_invoice_records(request.user):
            return Response(
                {'error': 'You do not have permission to delete invoice items.'},
                status=status.HTTP_403_FORBIDDEN
            )

        item, error = self.get_item(
            request,
            item_id
        )

        if error:
            return error

        invoice = item.invoice

        if invoice.payments.exists():
            return Response(
                {'error': 'Cannot delete items after payments are recorded.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            with transaction.atomic():

                item.delete()

                recalculate_invoice_totals(invoice)

        except Exception as error:
            return Response(
                {'error': str(error)},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response({
            'message': 'Invoice item deleted successfully.'
        })


# --------------------------------------------------
# PAYMENT LIST API
# GET /api/payments/
# --------------------------------------------------

class PaymentListAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        invoices, error = get_accessible_invoices(request)

        if error:
            return error

        payments = Payment.objects.filter(
            invoice__in=invoices
        ).select_related(
            'invoice',
            'received_by'
        ).order_by('-payment_date', '-created_at')

        invoice_id = request.query_params.get('invoice')

        if invoice_id:
            payments = payments.filter(
                invoice_id=invoice_id
            )

        serializer = PaymentSerializer(
            payments,
            many=True
        )

        return Response({
            'count': payments.count(),
            'results': serializer.data
        })


# --------------------------------------------------
# CREATE PAYMENT API
# POST /api/invoices/<invoice_id>/payments/
# --------------------------------------------------

class PaymentCreateAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, invoice_id):

        if not can_manage_payments(request.user):
            return Response(
                {'error': 'Only Admin or Accountant can record payments.'},
                status=status.HTTP_403_FORBIDDEN
            )

        invoices, error = get_accessible_invoices(request)

        if error:
            return error

        invoice = get_object_or_404(
            invoices,
            pk=invoice_id
        )

        serializer = PaymentSerializer(
            data=request.data
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            with transaction.atomic():

                invoice = Invoice.objects.select_for_update().get(
                    pk=invoice.id
                )

                amount = serializer.validated_data['amount']

                if amount > invoice.balance_due:
                    return Response(
                        {
                            'error': 'Payment exceeds invoice balance.',
                            'balance_available': str(invoice.balance_due)
                        },
                        status=status.HTTP_400_BAD_REQUEST
                    )

                payment = serializer.save(
                    invoice=invoice,
                    received_by=request.user
                )

        except (ValueError, Exception) as error:
            return Response(
                {'error': str(error)},
                status=status.HTTP_400_BAD_REQUEST
            )

        invoice.refresh_from_db()

        return Response({
            'message': 'Payment recorded successfully.',
            'payment': PaymentSerializer(payment).data,
            'invoice_balance': str(invoice.balance_due),
            'invoice_status': invoice.status
        }, status=status.HTTP_201_CREATED)


# --------------------------------------------------
# PAYMENT UPDATE / DELETE API
# PUT / PATCH / DELETE
# --------------------------------------------------

class PaymentDetailAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get_payment(self, request, payment_id):

        invoices, error = get_accessible_invoices(request)

        if error:
            return None, error

        payment = get_object_or_404(
            Payment.objects.filter(invoice__in=invoices),
            pk=payment_id
        )

        return payment, None

    def put(self, request, payment_id):

        return self.update_payment(
            request,
            payment_id,
            partial=False
        )

    def patch(self, request, payment_id):

        return self.update_payment(
            request,
            payment_id,
            partial=True
        )

    def update_payment(self, request, payment_id, partial):

        if not can_manage_payments(request.user):
            return Response(
                {'error': 'Only Admin or Accountant can update payments.'},
                status=status.HTTP_403_FORBIDDEN
            )

        payment, error = self.get_payment(
            request,
            payment_id
        )

        if error:
            return error

        serializer = PaymentSerializer(
            payment,
            data=request.data,
            partial=partial
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        invoice = payment.invoice

        new_amount = serializer.validated_data.get(
            'amount',
            payment.amount
        )

        try:
            with transaction.atomic():

                invoice = Invoice.objects.select_for_update().get(
                    pk=invoice.id
                )

                other_payments = invoice.payments.exclude(
                    pk=payment.id
                ).aggregate(
                    total=Sum('amount')
                )['total'] or Decimal('0.00')

                if other_payments + new_amount > invoice.total_amount:
                    return Response(
                        {
                            'error': 'Payment exceeds invoice balance.',
                            'balance_available': str(
                                invoice.total_amount - other_payments
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST
                    )

                serializer.save()

                recalculate_invoice_totals(invoice)

        except Exception as error:
            return Response(
                {'error': str(error)},
                status=status.HTTP_400_BAD_REQUEST
            )

        payment.refresh_from_db()
        invoice.refresh_from_db()

        return Response({
            'message': 'Payment updated successfully.',
            'payment': PaymentSerializer(payment).data,
            'invoice_balance': str(invoice.balance_due),
            'invoice_status': invoice.status
        })

    def delete(self, request, payment_id):

        if not request.user.roles.filter(name='Admin').exists():
            return Response(
                {'error': 'Only Admin can delete payment records.'},
                status=status.HTTP_403_FORBIDDEN
            )

        payment, error = self.get_payment(
            request,
            payment_id
        )

        if error:
            return error

        invoice = payment.invoice

        try:
            with transaction.atomic():

                invoice = Invoice.objects.select_for_update().get(
                    pk=invoice.id
                )

                payment.delete()

                recalculate_invoice_totals(invoice)

        except Exception as error:
            return Response(
                {'error': str(error)},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response({
            'message': 'Payment deleted and invoice totals recalculated successfully.'
        })


# --------------------------------------------------
# PAYMENT HISTORY API
# GET /api/invoices/<invoice_id>/payments/history/
# --------------------------------------------------

class PaymentHistoryAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request, invoice_id):

        invoices, error = get_accessible_invoices(request)

        if error:
            return error

        invoice = get_object_or_404(
            invoices,
            pk=invoice_id
        )

        payments = invoice.payments.select_related(
            'received_by'
        ).order_by('-payment_date', '-created_at')

        serializer = PaymentSerializer(
            payments,
            many=True
        )

        return Response({
            'invoice_id': invoice.id,
            'invoice_number': invoice.invoice_number,
            'total_amount': str(invoice.total_amount),
            'amount_paid': str(invoice.amount_paid),
            'balance_due': str(invoice.balance_due),
            'payment_count': payments.count(),
            'payments': serializer.data
        })


# --------------------------------------------------
# PROJECT FINANCIAL SUMMARY API
# GET /api/projects/<project_id>/billing/summary/
# --------------------------------------------------

class ProjectBillingSummaryAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request, project_id):

        project, error = check_billing_project_access(
            request,
            project_id,
            allow_client=True
        )

        if error:
            return error

        invoices = Invoice.objects.filter(
            project=project
        )

        summary = invoices.aggregate(
            total_invoiced=Sum('total_amount'),
            total_paid=Sum('amount_paid'),
            total_balance=Sum('balance_due')
        )

        return Response({
            'project_id': project.id,
            'project_name': project.name,
            'invoice_count': invoices.count(),
            'total_invoiced': str(
                summary['total_invoiced'] or Decimal('0.00')
            ),
            'total_paid': str(
                summary['total_paid'] or Decimal('0.00')
            ),
            'total_balance': str(
                summary['total_balance'] or Decimal('0.00')
            ),
            'invoices_by_status': {
                item['status']: item['count']
                for item in invoices.values('status').annotate(
                    count=models.Count('id')
                )
            }
        })


# --------------------------------------------------
# FINANCIAL REPORT API
# GET /api/financial-reports/
# Requires view_financials
# --------------------------------------------------

class FinancialReportsAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        user = request.user

        is_admin = user.roles.filter(name='Admin').exists()

        permissions = get_user_permissions(user)

        if not is_admin and 'view_financials' not in permissions:
            return Response(
                {'error': 'You do not have permission to view financial reports.'},
                status=status.HTTP_403_FORBIDDEN
            )

        invoices = Invoice.objects.exclude(
            project__status='completed'
        )

        if not is_admin:

            assigned_project_ids = ProjectAssignment.objects.filter(
                user=user,
                is_active=True
            ).values_list(
                'project_id',
                flat=True
            ).distinct()

            invoices = invoices.filter(
                project_id__in=assigned_project_ids
            )

        summary = invoices.aggregate(
            total_invoiced=Sum('total_amount'),
            total_paid=Sum('amount_paid'),
            total_balance=Sum('balance_due')
        )

        return Response({
            'invoice_count': invoices.count(),
            'total_invoiced': str(
                summary['total_invoiced'] or Decimal('0.00')
            ),
            'total_paid': str(
                summary['total_paid'] or Decimal('0.00')
            ),
            'total_balance': str(
                summary['total_balance'] or Decimal('0.00')
            )
        })


# --------------------------------------------------
# INVOICE PDF DOWNLOAD API
# GET /api/invoices/<invoice_id>/pdf/
# --------------------------------------------------

class InvoicePDFAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request, invoice_id):

        invoices, error = get_accessible_invoices(request)

        if error:
            return error

        invoice = get_object_or_404(
            invoices,
            pk=invoice_id
        )

        from io import BytesIO
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas

        buffer = BytesIO()

        pdf = canvas.Canvas(
            buffer,
            pagesize=A4
        )

        width, height = A4

        y = height - 50

        pdf.setFont('Helvetica-Bold', 18)
        pdf.drawString(40, y, 'ArchitectPACE')

        y -= 35

        pdf.setFont('Helvetica-Bold', 14)
        pdf.drawString(40, y, 'INVOICE')

        y -= 30

        pdf.setFont('Helvetica', 10)

        details = [
            f'Invoice Number: {invoice.invoice_number}',
            f'Project: {invoice.project.name}',
            f'Client: {invoice.client.user.username}',
            f'Invoice Date: {invoice.invoice_date}',
            f'Due Date: {invoice.due_date}',
            f'Status: {invoice.status}',
        ]

        for line in details:
            pdf.drawString(40, y, line)
            y -= 18

        y -= 15

        pdf.setFont('Helvetica-Bold', 10)
        pdf.drawString(40, y, 'Description')
        pdf.drawString(350, y, 'Qty')
        pdf.drawString(410, y, 'Unit Price')
        pdf.drawString(500, y, 'Amount')

        y -= 18

        pdf.setFont('Helvetica', 9)

        for item in invoice.items.all():

            if y < 80:
                pdf.showPage()
                y = height - 50
                pdf.setFont('Helvetica', 9)

            pdf.drawString(
                40, y,
                item.description[:55]
            )

            pdf.drawRightString(
                390, y,
                str(item.quantity)
            )

            pdf.drawRightString(
                475, y,
                str(item.unit_price)
            )

            pdf.drawRightString(
                555, y,
                str(item.amount)
            )

            y -= 18

        y -= 20

        totals = [
            f'Subtotal: {invoice.subtotal}',
            f'Tax ({invoice.tax_percentage}%): {invoice.tax_amount}',
            f'Discount: {invoice.discount}',
            f'Total: {invoice.total_amount}',
            f'Amount Paid: {invoice.amount_paid}',
            f'Balance Due: {invoice.balance_due}',
        ]

        for line in totals:

            if y < 60:
                pdf.showPage()
                y = height - 50

            pdf.drawRightString(
                555, y, line
            )

            y -= 18

        pdf.save()

        buffer.seek(0)

        response = HttpResponse(
            buffer.getvalue(),
            content_type='application/pdf'
        )

        response['Content-Disposition'] = (
            f'attachment; filename="{invoice.invoice_number}.pdf"'
        )

        return response




# --------------------------------------------------
# NOTIFICATION LIST API
# --------------------------------------------------

class NotificationListAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        notifications = Notification.objects.filter(
            recipient=request.user
        ).order_by('-created_at')

        serializer = NotificationSerializer(
            notifications,
            many=True
        )

        return Response({
            'count': notifications.count(),
            'unread_count': notifications.filter(
                is_read=False
            ).count(),
            'results': serializer.data
        }, status=status.HTTP_200_OK)


# --------------------------------------------------
# NOTIFICATION DETAIL API
# --------------------------------------------------

class NotificationDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        notification = get_object_or_404(
            Notification,
            pk=pk,
            recipient=request.user
        )

        serializer = NotificationSerializer(notification)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    def delete(self, request, pk):
        notification = get_object_or_404(
            Notification,
            pk=pk,
            recipient=request.user
        )

        notification.delete()

        return Response({
            'message': 'Notification deleted successfully.'
        }, status=status.HTTP_200_OK)


# --------------------------------------------------
# MARK NOTIFICATION AS READ API
# --------------------------------------------------

class NotificationMarkReadAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        notification = get_object_or_404(
            Notification,
            pk=pk,
            recipient=request.user
        )

        if not notification.is_read:
            notification.is_read = True
            notification.save(update_fields=['is_read'])

        serializer = NotificationSerializer(notification)

        return Response({
            'message': 'Notification marked as read.',
            'notification': serializer.data
        }, status=status.HTTP_200_OK)


# --------------------------------------------------
# MARK ALL NOTIFICATIONS AS READ API
# --------------------------------------------------

class NotificationMarkAllReadAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request):
        updated_count = Notification.objects.filter(
            recipient=request.user,
            is_read=False
        ).update(is_read=True)

        return Response({
            'message': 'All notifications marked as read.',
            'updated_count': updated_count
        }, status=status.HTTP_200_OK)


# --------------------------------------------------
# NOTIFICATION UNREAD COUNT API
# --------------------------------------------------

class NotificationUnreadCountAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        unread_count = Notification.objects.filter(
            recipient=request.user,
            is_read=False
        ).count()

        return Response({
            'unread_count': unread_count
        }, status=status.HTTP_200_OK)




# --------------------------------------------------
# DAILY SITE REPORT LIST & CREATE API
# GET  /api/daily-reports/
# POST /api/daily-reports/
# --------------------------------------------------

class DailySiteReportListCreateAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get_accessible_projects(self, request):

        user = request.user

        is_admin = user.roles.filter(
            name='Admin'
        ).exists()

        if is_admin:
            return Project.objects.all(), None

        permissions = get_user_permissions(user)

        if 'manage_reports' not in permissions:
            return None, Response(
                {
                    'error': 'You do not have permission to manage reports.'
                },
                status=status.HTTP_403_FORBIDDEN
            )

        assigned_project_ids = ProjectAssignment.objects.filter(
            user=user,
            is_active=True
        ).values_list(
            'project_id',
            flat=True
        ).distinct()

        return Project.objects.filter(
            id__in=assigned_project_ids
        ), None

    # GET - List Daily Site Reports
    def get(self, request):

        projects, error = self.get_accessible_projects(request)

        if error:
            return error

        reports = DailySiteReport.objects.filter(
            project__in=projects
        ).select_related(
            'project',
            'stage',
            'submitted_by'
        ).order_by(
            '-report_date',
            '-created_at'
        )

        serializer = DailySiteReportSerializer(
            reports,
            many=True
        )

        return Response({
            'count': reports.count(),
            'results': serializer.data
        })

    # POST - Create Daily Site Report
    def post(self, request):

        projects, error = self.get_accessible_projects(request)

        if error:
            return error

        serializer = DailySiteReportSerializer(
            data=request.data
        )

        if serializer.is_valid():

            project = serializer.validated_data['project']

            if not projects.filter(
                pk=project.pk
            ).exists():

                return Response(
                    {
                        'error': 'You are not assigned to this project.'
                    },
                    status=status.HTTP_403_FORBIDDEN
                )

            report = serializer.save(
                submitted_by=request.user
            )

            return Response({
                'message': 'Daily site report created successfully.',
                'report': DailySiteReportSerializer(report).data
            }, status=status.HTTP_201_CREATED)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


# --------------------------------------------------
# DAILY SITE REPORT DETAIL API
# GET    /api/daily-reports/<pk>/
# PUT    /api/daily-reports/<pk>/
# PATCH  /api/daily-reports/<pk>/
# DELETE /api/daily-reports/<pk>/
# --------------------------------------------------

class DailySiteReportDetailAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get_report(self, request, pk):

        user = request.user

        is_admin = user.roles.filter(
            name='Admin'
        ).exists()

        if not is_admin:

            permissions = get_user_permissions(user)

            if 'manage_reports' not in permissions:
                return None, Response(
                    {
                        'error': 'You do not have permission to manage reports.'
                    },
                    status=status.HTTP_403_FORBIDDEN
                )

            assigned_project_ids = ProjectAssignment.objects.filter(
                user=user,
                is_active=True
            ).values_list(
                'project_id',
                flat=True
            ).distinct()

            reports = DailySiteReport.objects.filter(
                project_id__in=assigned_project_ids
            )

        else:

            reports = DailySiteReport.objects.all()

        report = get_object_or_404(
            reports.select_related(
                'project',
                'stage',
                'submitted_by'
            ),
            pk=pk
        )

        return report, None

    # GET - Report Detail
    def get(self, request, pk):

        report, error = self.get_report(request, pk)

        if error:
            return error

        serializer = DailySiteReportSerializer(report)

        return Response(serializer.data)

    # PUT/PATCH - Update Report
    def put(self, request, pk):

        return self.update_report(request, pk, partial=False)

    def patch(self, request, pk):

        return self.update_report(request, pk, partial=True)

    def update_report(self, request, pk, partial=False):

        report, error = self.get_report(request, pk)

        if error:
            return error

        serializer = DailySiteReportSerializer(
            report,
            data=request.data,
            partial=partial
        )

        if serializer.is_valid():

            updated_report = serializer.save()

            return Response({
                'message': 'Daily site report updated successfully.',
                'report': DailySiteReportSerializer(
                    updated_report
                ).data
            })

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    # DELETE - Delete Report
    def delete(self, request, pk):

        report, error = self.get_report(request, pk)

        if error:
            return error

        report.delete()

        return Response({
            'message': 'Daily site report deleted successfully.'
        })




# --------------------------------------------------
# PROJECT ASSIGNMENT LIST AND CREATE API
# GET /api/assignments/
# POST /api/assignments/
# --------------------------------------------------

class ProjectAssignmentListCreateAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get_accessible_projects(self, user):

        is_admin = user.roles.filter(
            name='Admin'
        ).exists()

        if is_admin:
            return Project.objects.all()

        assigned_project_ids = ProjectAssignment.objects.filter(
            user=user,
            is_active=True
        ).values_list(
            'project_id',
            flat=True
        ).distinct()

        return Project.objects.filter(
            id__in=assigned_project_ids
        )

    def check_permission(self, user):

        is_admin = user.roles.filter(
            name='Admin'
        ).exists()

        if is_admin:
            return True

        permissions = get_user_permissions(user)

        return 'manage_assignments' in permissions

    def get(self, request):

        user = request.user

        if not self.check_permission(user):
            return Response(
                {'error': 'You do not have permission to view assignments.'},
                status=status.HTTP_403_FORBIDDEN
            )

        accessible_projects = self.get_accessible_projects(user)

        assignments = ProjectAssignment.objects.filter(
            project__in=accessible_projects
        ).select_related(
            'project',
            'user',
            'role'
        ).order_by('-assigned_at')

        serializer = ProjectAssignmentSerializer(
            assignments,
            many=True
        )

        return Response({
            'count': assignments.count(),
            'results': serializer.data
        })

    def post(self, request):

        user = request.user

        if not self.check_permission(user):
            return Response(
                {'error': 'You do not have permission to create assignments.'},
                status=status.HTTP_403_FORBIDDEN
            )

        project_id = request.data.get('project')

        accessible_projects = self.get_accessible_projects(user)

        if not accessible_projects.filter(
            id=project_id
        ).exists():

            return Response(
                {'error': 'You do not have access to this project.'},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = ProjectAssignmentSerializer(
            data=request.data
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        assignment = serializer.save()

        response_serializer = ProjectAssignmentSerializer(
            assignment
        )

        return Response(
            {
                'message': 'Project assignment created successfully.',
                'assignment': response_serializer.data
            },
            status=status.HTTP_201_CREATED
        )


# --------------------------------------------------
# PROJECT ASSIGNMENT DETAIL API
# GET /api/assignments/<pk>/
# PUT /api/assignments/<pk>/
# PATCH /api/assignments/<pk>/
# DELETE /api/assignments/<pk>/
# --------------------------------------------------

class ProjectAssignmentDetailAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get_accessible_projects(self, user):

        is_admin = user.roles.filter(
            name='Admin'
        ).exists()

        if is_admin:
            return Project.objects.all()

        assigned_project_ids = ProjectAssignment.objects.filter(
            user=user,
            is_active=True
        ).values_list(
            'project_id',
            flat=True
        ).distinct()

        return Project.objects.filter(
            id__in=assigned_project_ids
        )

    def check_permission(self, user):

        is_admin = user.roles.filter(
            name='Admin'
        ).exists()

        if is_admin:
            return True

        permissions = get_user_permissions(user)

        return 'manage_assignments' in permissions

    def get_assignment(self, request, pk):

        user = request.user

        if not self.check_permission(user):
            return None, Response(
                {'error': 'You do not have permission to manage assignments.'},
                status=status.HTTP_403_FORBIDDEN
            )

        accessible_projects = self.get_accessible_projects(user)

        assignment = get_object_or_404(
            ProjectAssignment.objects.select_related(
                'project',
                'user',
                'role'
            ).filter(
                project__in=accessible_projects
            ),
            pk=pk
        )

        return assignment, None

    def get(self, request, pk):

        assignment, error = self.get_assignment(
            request,
            pk
        )

        if error:
            return error

        serializer = ProjectAssignmentSerializer(
            assignment
        )

        return Response(serializer.data)

    def update_assignment(self, request, pk, partial=False):

        assignment, error = self.get_assignment(
            request,
            pk
        )

        if error:
            return error

        serializer = ProjectAssignmentSerializer(
            assignment,
            data=request.data,
            partial=partial
        )

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        new_project = serializer.validated_data.get(
            'project',
            assignment.project
        )

        if not self.get_accessible_projects(
            request.user
        ).filter(
            id=new_project.id
        ).exists():

            return Response(
                {'error': 'You do not have access to the selected project.'},
                status=status.HTTP_403_FORBIDDEN
            )

        assignment = serializer.save()

        response_serializer = ProjectAssignmentSerializer(
            assignment
        )

        return Response({
            'message': 'Project assignment updated successfully.',
            'assignment': response_serializer.data
        })

    def put(self, request, pk):

        return self.update_assignment(
            request,
            pk,
            partial=False
        )

    def patch(self, request, pk):

        return self.update_assignment(
            request,
            pk,
            partial=True
        )

    def delete(self, request, pk):

        assignment, error = self.get_assignment(
            request,
            pk
        )

        if error:
            return error

        assignment.delete()

        return Response({
            'message': 'Project assignment deleted successfully.'
        })




# ==================================================
# USER MANAGEMENT API
# ==================================================

def has_user_management_access(user):
    return (
        is_staff_user(user)
        and 'manage_users' in get_user_permissions(user)
    )


class UserListCreateAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        if not has_user_management_access(request.user):
            return Response(
                {'error': 'You do not have permission to manage users.'},
                status=status.HTTP_403_FORBIDDEN
            )

        users = User.objects.prefetch_related(
            'roles'
        ).order_by('username')

        serializer = UserManagementSerializer(
            users,
            many=True,
            context={'request': request}
        )

        return Response(serializer.data)

    def post(self, request):

        if not has_user_management_access(request.user):
            return Response(
                {'error': 'You do not have permission to create users.'},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = UserManagementSerializer(
            data=request.data,
            context={'request': request}
        )

        if serializer.is_valid():
            user = serializer.save()

            log_activity(
                user=request.user,
                action='create',
                description=f'Created user account: {user.username}',
                request=request
            )

            return Response(
                {
                    'message': 'User created successfully.',
                    'data': serializer.data
                },
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


class UserDetailAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get_user_object(self, user_id):

        return get_object_or_404(
            User.objects.prefetch_related('roles'),
            id=user_id
        )

    def get(self, request, pk):

        if not has_user_management_access(request.user):
            return Response(
                {'error': 'You do not have permission to view users.'},
                status=status.HTTP_403_FORBIDDEN
            )

        user = self.get_user_object(pk)

        serializer = UserManagementSerializer(
            user,
            context={'request': request}
        )

        return Response(serializer.data)

    def put(self, request, pk):
        return self.update_user(request, pk, partial=False)

    def patch(self, request, pk):
        return self.update_user(request, pk, partial=True)

    def update_user(self, request, pk, partial):

        if not has_user_management_access(request.user):
            return Response(
                {'error': 'You do not have permission to update users.'},
                status=status.HTTP_403_FORBIDDEN
            )

        user = self.get_user_object(pk)

        serializer = UserManagementSerializer(
            user,
            data=request.data,
            partial=partial,
            context={'request': request}
        )

        if serializer.is_valid():
            updated_user = serializer.save()

            log_activity(
                user=request.user,
                action='update',
                description=f'Updated user account: {updated_user.username}',
                request=request
            )

            return Response({
                'message': 'User updated successfully.',
                'data': serializer.data
            })

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    def delete(self, request, pk):

        if not has_user_management_access(request.user):
            return Response(
                {'error': 'You do not have permission to deactivate users.'},
                status=status.HTTP_403_FORBIDDEN
            )

        user = self.get_user_object(pk)

        if user == request.user:
            return Response(
                {'error': 'You cannot deactivate your own account.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not user.is_active:
            return Response(
                {'message': 'User is already inactive.'},
                status=status.HTTP_200_OK
            )

        user.is_active = False
        user.save(update_fields=['is_active'])

        log_activity(
            user=request.user,
            action='delete',
            description=f'Deactivated user account: {user.username}',
            request=request
        )

        return Response({
            'message': 'User deactivated successfully.'
        }, status=status.HTTP_200_OK)




# ==================================================
# CLIENT MANAGEMENT API
# ==================================================

def has_client_management_access(user):
    return (
        is_admin_user(user)
        and 'manage_users' in get_user_permissions(user)
    )


class ClientListCreateAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        if not has_client_management_access(request.user):
            return Response(
                {'error': 'You do not have permission to view clients.'},
                status=status.HTTP_403_FORBIDDEN
            )

        clients = Client.objects.select_related(
            'user', 'approved_by'
        ).order_by('-created_at')

        serializer = ClientManagementSerializer(
            clients,
            many=True,
            context={'request': request}
        )

        return Response(serializer.data)

    def post(self, request):

        if not has_client_management_access(request.user):
            return Response(
                {'error': 'You do not have permission to create clients.'},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = ClientManagementSerializer(
            data=request.data,
            context={'request': request}
        )

        if serializer.is_valid():

            client = serializer.save()

            log_activity(
                user=request.user,
                action='create',
                description=f'Created client profile: {client.user.username}',
                request=request
            )

            return Response(
                {
                    'message': 'Client created successfully.',
                    'data': serializer.data
                },
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )



class ClientDetailAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get_client_object(self, pk):
        return get_object_or_404(
            Client.objects.select_related('user', 'approved_by'),
            pk=pk
        )

    def get(self, request, pk):

        if not has_client_management_access(request.user):
            return Response(
                {'error': 'You do not have permission to view clients.'},
                status=status.HTTP_403_FORBIDDEN
            )

        client = self.get_client_object(pk)

        serializer = ClientManagementSerializer(
            client,
            context={'request': request}
        )

        return Response(serializer.data)

    def patch(self, request, pk):

        if not has_client_management_access(request.user):
            return Response(
                {'error': 'You do not have permission to update clients.'},
                status=status.HTTP_403_FORBIDDEN
            )

        client = self.get_client_object(pk)

        serializer = ClientManagementSerializer(
            client,
            data=request.data,
            partial=True,
            context={'request': request}
        )

        if serializer.is_valid():
            serializer.save()

            log_activity(
                user=request.user,
                action='update',
                description=f'Updated client profile: {client.user.username}',
                request=request
            )

            return Response({
                'message': 'Client updated successfully.',
                'data': serializer.data
            })

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )





class ClientAccessAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):

        if not has_client_management_access(request.user):
            return Response(
                {'error': 'You do not have permission to manage client access.'},
                status=status.HTTP_403_FORBIDDEN
            )

        client = get_object_or_404(Client, pk=pk)

        action = request.data.get('action')

        if action == 'approve':

            client.access_status = 'approved'
            client.approved_at = timezone.now()
            client.approved_by = request.user
            client.is_active = True
            client.save()

            message = 'Client access approved successfully.'

        elif action == 'revoke':

            client.access_status = 'revoked'
            client.is_active = False
            client.approved_at = None
            client.approved_by = None
            client.save()

            message = 'Client access revoked successfully.'

        else:
            return Response(
                {
                    'error': "Invalid action. Use 'approve' or 'revoke'."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        log_activity(
            user=request.user,
            action='update',
            description=f'{message} Client: {client.user.username}',
            request=request
        )

        serializer = ClientManagementSerializer(
            client,
            context={'request': request}
        )

        return Response({
            'message': message,
            'data': serializer.data
        })



from django.db import transaction, IntegrityError
from identity.models import Role


class ClientCreateAccountAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        if not is_admin_user(request.user):
            return Response(
                {'error': 'Only Admin can create client accounts.'},
                status=status.HTTP_403_FORBIDDEN
            )

        first_name = request.data.get('first_name', '').strip()
        last_name = request.data.get('last_name', '').strip()
        email = request.data.get('email', '').strip().lower()
        phone = request.data.get('phone', '').strip()
        password = request.data.get('password', '')

        company_name = request.data.get('company_name', '').strip()
        address = request.data.get('address', '').strip()
        city = request.data.get('city', '').strip()
        state = request.data.get('state', '').strip()
        country = request.data.get('country', 'India').strip() or 'India'

        if not first_name or not email or not password:
            return Response(
                {
                    'error': 'First name, email and password are required.'
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        if User.objects.filter(email__iexact=email).exists():
            return Response(
                {'error': 'This email address is already registered.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        client_role = Role.objects.filter(name='Client').first()

        if client_role is None:
            return Response(
                {'error': 'Client role does not exist.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            with transaction.atomic():

                base_username = email.split('@')[0]
                username = base_username
                counter = 1

                while User.objects.filter(username=username).exists():
                    username = f'{base_username}{counter}'
                    counter += 1

                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name,
                    phone=phone,
                    is_active=True
                )

                user.roles.add(client_role)

                client = Client.objects.create(
                    user=user,
                    profile_photo=request.FILES.get('profile_photo'),
                    company_name=company_name,
                    address=address,
                    city=city,
                    state=state,
                    country=country,
                    access_status='pending',
                    is_active=True
                )

            log_activity(
                user=request.user,
                action='create',
                description=f'Created client account for {email}',
                request=request
            )

            serializer = ClientManagementSerializer(
                client,
                context={'request': request}
            )

            return Response(
                {
                    'message': 'Client account created successfully. Waiting for approval.',
                    'data': serializer.data
                },
                status=status.HTTP_201_CREATED
            )

        except IntegrityError:
            return Response(
                {
                    'error': 'Unable to create client. Username or email may already exist.'
                },
                status=status.HTTP_400_BAD_REQUEST
            )


class ProjectTransferAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, client_id, project_id):

        if not is_admin_user(request.user):
            return Response(
                {'error': 'Only Admin can transfer projects.'},
                status=status.HTTP_403_FORBIDDEN
            )

        client = get_object_or_404(Client, pk=client_id)

        project = get_object_or_404(
            Project,
            pk=project_id,
            client=client
        )

        if project.status == 'completed':
            return Response(
                {'error': 'Completed projects cannot be transferred.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        new_client_id = request.data.get('new_client_id')

        if not new_client_id:
            return Response(
                {'error': 'New client ID is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        new_client = get_object_or_404(
            Client,
            pk=new_client_id
        )

        if new_client.pk == client.pk:
            return Response(
                {'error': 'Project already belongs to this client.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        project.client = new_client
        project.save(update_fields=['client', 'updated_at'])

        log_activity(
            user=request.user,
            action='update',
            description=(
                f'Transferred project {project.project_code} '
                f'from client {client.user.username} '
                f'to client {new_client.user.username}'
            ),
            request=request
        )

        return Response({
            'message': 'Project transferred successfully.',
            'project_id': project.id,
            'project_code': project.project_code,
            'project_name': project.name,
            'previous_client_id': client.id,
            'new_client_id': new_client.id
        }, status=status.HTTP_200_OK)


class ProjectRemoveAccessAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, client_id, project_id):

        if not is_admin_user(request.user):
            return Response(
                {'error': 'Only Admin can remove project access.'},
                status=status.HTTP_403_FORBIDDEN
            )

        client = get_object_or_404(Client, pk=client_id)

        project = get_object_or_404(
            Project,
            pk=project_id,
            client=client
        )

        if project.status == 'completed':
            return Response(
                {'error': 'Completed projects cannot have client access removed.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        project.client = None
        project.save(update_fields=['client', 'updated_at'])

        log_activity(
            user=request.user,
            action='update',
            description=(
                f'Removed client access from project '
                f'{project.project_code} for {client.user.username}'
            ),
            request=request
        )

        return Response({
            'message': 'Project access removed successfully.',
            'project_id': project.id,
            'project_code': project.project_code,
            'project_name': project.name,
            'previous_client_id': client.id,
            'client': None
        }, status=status.HTTP_200_OK)



class ActivityHistoryAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):

        # Admin-only access
        if not is_admin_user(request.user):
            return Response(
                {'error': 'Only Admin can access activity history.'},
                status=status.HTTP_403_FORBIDDEN
            )

        activities = ActivityLog.objects.select_related(
            'user',
            'project'
        ).all()

        # Search filter
        search = request.query_params.get('search', '').strip()

        if search:
            activities = activities.filter(
                Q(description__icontains=search) |
                Q(user__username__icontains=search) |
                Q(project__name__icontains=search) |
                Q(project__project_code__icontains=search)
            )

        # Action filter
        action = request.query_params.get('action', '').strip()

        if action:
            activities = activities.filter(action=action)

        # Project filter
        project_id = request.query_params.get('project_id', '').strip()

        if project_id:
            activities = activities.filter(project_id=project_id)

        # Pagination
        paginator = Paginator(activities, 20)

        page_number = request.query_params.get('page', 1)
        page_obj = paginator.get_page(page_number)

        serializer = ActivityLogSerializer(
            page_obj.object_list,
            many=True
        )

        return Response({
            'count': paginator.count,
            'total_pages': paginator.num_pages,
            'current_page': page_obj.number,
            'next': page_obj.has_next(),
            'previous': page_obj.has_previous(),
            'results': serializer.data
        }, status=status.HTTP_200_OK)




class DashboardAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        user = request.user

        # ----------------------------------
        # STAFF / ADMIN DASHBOARD
        # ----------------------------------

        if is_staff_user(user):

            permissions = get_user_permissions(user)

            if 'view_projects' not in permissions:
                return Response(
                    {'error': 'You do not have permission to view the dashboard.'},
                    status=status.HTTP_403_FORBIDDEN
                )

            roles = list(
                user.roles.values_list('name', flat=True)
            )

            assignments = (
                user.project_assignments
                .filter(is_active=True)
                .exclude(project__status='completed')
                .select_related('project', 'role', 'project__client')
            )

            # Group multiple assignments under one project
            project_groups = {}

            for assignment in assignments:

                project_id = assignment.project_id

                if project_id not in project_groups:
                    project_groups[project_id] = {
                        'project': assignment.project,
                        'assigned_roles': set()
                    }

                project_groups[project_id]['assigned_roles'].add(
                    assignment.role.name
                )

            project_data = []

            for item in project_groups.values():

                serialized_project = ProjectSerializer(
                    item['project'],
                    context={'request': request}
                ).data

                serialized_project['assigned_roles'] = sorted(
                    item['assigned_roles']
                )

                project_data.append(serialized_project)

            notifications = Notification.objects.filter(
                recipient=user
            ).order_by('-created_at')

            unread_count = notifications.filter(
                is_read=False
            ).count()

            recent_notifications = notifications[:5]

            return Response({
                'dashboard_type': 'staff',
                'dashboard_title': (
                    'Combined Staff Dashboard'
                    if len(roles) > 1
                    else f'{roles[0]} Dashboard' if roles
                    else 'Staff Dashboard'
                ),
                'roles': roles,
                'permissions': sorted(permissions),
                'statistics': {
                    'total_assigned_projects': len(project_data),
                    'unread_notifications': unread_count,
                },
                'projects': project_data,
                'notifications': NotificationSerializer(
                    recent_notifications,
                    many=True
                ).data,
            })

        # ----------------------------------
        # CLIENT DASHBOARD
        # ----------------------------------

        try:
            client = user.client_profile
        except Client.DoesNotExist:
            return Response(
                {'error': 'No client profile found.'},
                status=status.HTTP_404_NOT_FOUND
            )

        if client.access_status != 'approved':
            return Response(
                {'error': 'Your client access is not approved.'},
                status=status.HTTP_403_FORBIDDEN
            )

        projects = (
            client.projects
            .exclude(status='completed')
            .select_related('client')
        )

        total_projects = client.projects.count()

        ongoing_projects = projects.filter(
            status='ongoing'
        ).count()

        completed_projects = client.projects.filter(
            status='completed'
        ).count()

        # Project list with unread message counts
        project_data = ProjectSerializer(
            projects,
            many=True,
            context={'request': request}
        ).data

        for project_item in project_data:

            project_item['unread_messages'] = MessageRead.objects.filter(
                message__project_id=project_item['id'],
                user=user,
                is_read=False
            ).count()

        # Client invoices - own projects only
        invoices = (
            Invoice.objects
            .filter(
                client=client,
                project__in=projects
            )
            .exclude(status='cancelled')
        )

        invoice_summary = invoices.aggregate(
            total_invoiced=Sum('total_amount'),
            total_paid=Sum('amount_paid'),
            total_balance=Sum('balance_due')
        )

        total_invoiced = (
            invoice_summary['total_invoiced'] or Decimal('0.00')
        )

        total_paid = (
            invoice_summary['total_paid'] or Decimal('0.00')
        )

        total_balance = (
            invoice_summary['total_balance'] or Decimal('0.00')
        )

        unpaid_invoice_count = invoices.filter(
            balance_due__gt=0
        ).count()

        average_progress = projects.aggregate(
            average=models.Avg('progress')
        )['average'] or 0

        notifications = Notification.objects.filter(
            recipient=user
        ).order_by('-created_at')

        unread_notification_count = notifications.filter(
            is_read=False
        ).count()

        recent_invoices = invoices.order_by(
            '-created_at'
        ).prefetch_related('items', 'payments')[:5]

        recent_notifications = notifications[:5]

        return Response({
            'dashboard_type': 'client',

            'statistics': {
                'total_projects': total_projects,
                'active_projects': projects.count(),
                'ongoing_projects': ongoing_projects,
                'completed_projects': completed_projects,
                'average_progress': round(average_progress),
                'unread_notifications': unread_notification_count,
            },

            'projects': project_data,

            'financial_summary': {
                'total_invoiced': total_invoiced,
                'total_paid': total_paid,
                'total_balance': total_balance,
                'unpaid_invoice_count': unpaid_invoice_count,
            },

            'recent_invoices': InvoiceSerializer(
                recent_invoices,
                many=True,
                context={'request': request}
            ).data,

            'notifications': NotificationSerializer(
                recent_notifications,
                many=True
            ).data,
        })




class ClientPasswordResetRequestAPIView(APIView):
    """
    Client password reset request.
    Admin approval and email sending remain in the existing web workflow.
    """

    permission_classes = []

    def post(self, request):
        email = request.data.get('email', '').strip().lower()

        if not email:
            return Response(
                {'message': 'If an eligible client account exists, a password reset request has been submitted for admin approval.'},
                status=status.HTTP_200_OK
            )

        user = User.objects.filter(email__iexact=email).first()

        if user:
            try:
                client = user.client_profile

                if (
                    user.is_active
                    and client.is_active
                    and client.access_status == 'approved'
                ):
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

        return Response(
            {
                'message': (
                    'If an eligible client account exists, '
                    'a password reset request has been submitted '
                    'for admin approval.'
                )
            },
            status=status.HTTP_200_OK
        )


class ClientPasswordResetConfirmAPIView(APIView):
    """
    Confirm client password reset using the approved email token.
    """

    permission_classes = []

    def post(self, request):
        uid = request.data.get('uid', '')
        token = request.data.get('token', '')
        password_data = {
            'new_password1': request.data.get('new_password', ''),
            'new_password2': request.data.get('confirm_password', ''),
        }

        if not uid or not token:
            return Response(
                {'error': 'UID and token are required.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            user_id = force_str(urlsafe_base64_decode(uid))
            user = User.objects.get(pk=user_id)

        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            return Response(
                {'error': 'Invalid or expired password reset link.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not default_token_generator.check_token(user, token):
            return Response(
                {'error': 'Invalid or expired password reset link.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            client = user.client_profile

        except Client.DoesNotExist:
            return Response(
                {'error': 'Invalid password reset request.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        reset_request = ClientPasswordResetRequest.objects.filter(
            client=client,
            status='approved',
            email_sent_at__isnull=False
        ).order_by('-email_sent_at').first()

        if (
            not user.is_active
            or not client.is_active
            or client.access_status != 'approved'
            or reset_request is None
        ):
            return Response(
                {'error': 'Password reset is not authorized.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        form = SetPasswordForm(user, password_data)

        if not form.is_valid():
            return Response(
                {'errors': form.errors},
                status=status.HTTP_400_BAD_REQUEST
            )

        form.save()

        reset_request.status = 'used'
        reset_request.save(update_fields=['status'])

        return Response(
            {'message': 'Password has been reset successfully.'},
            status=status.HTTP_200_OK
        )




class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer






class ClientProfilePhotoAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        try:
            client = Client.objects.get(user=request.user)

            if client.profile_photo:
                photo_url = request.build_absolute_uri(
                    client.profile_photo.url
                )
            else:
                photo_url = None

            return Response({
                'profile_photo': photo_url
            })

        except Client.DoesNotExist:
            return Response(
                {'message': 'Client profile not found.'},
                status=404
            )
