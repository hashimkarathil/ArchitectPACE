from rest_framework import serializers
from identity.models import User, Role
from assignments.models import ProjectAssignment
from projects.models import Project
from accounts.permissions import get_user_permissions
from clients.models import Client
from stages.models import ProjectStage, ProgressUpdate
from tasks.models import Task, TaskProgressUpdate
from documents.models import Document
from media.models import Media
from communication.models import Message, MessageRead, ProjectChatAccess
from communication.models import MessageRead
from issues.models import Issue, IssueUpdate
from resources.models import Resource, ResourceTransaction
from billing.models import Invoice, InvoiceItem, Payment
from decimal import Decimal
from notifications.models import Notification
from reports.models import DailySiteReport
from assignments.models import ProjectAssignment
from clients.models import Client
from activity.models import ActivityLog
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer




class UserProfileSerializer(serializers.ModelSerializer):

    roles = serializers.StringRelatedField(many=True, read_only=True)

    profile_photo = serializers.SerializerMethodField()

    class Meta:
        model = User

        fields = [
            'id',
            'username',
            'first_name',
            'last_name',
            'email',
            'phone',
            'profile_photo',
            'email_verified',
            'phone_verified',
            'roles',
        ]

        read_only_fields = fields

    def get_profile_photo(self, obj):
        request = self.context.get('request')

        if obj.profile_photo:
            photo_url = obj.profile_photo.url

            if request:
                return request.build_absolute_uri(photo_url)

            return photo_url

        return None





class ProjectAssignmentSerializer(serializers.ModelSerializer):

    project_name = serializers.CharField(
        source='project.name',
        read_only=True
    )

    project_code = serializers.CharField(
        source='project.project_code',
        read_only=True
    )

    role_name = serializers.CharField(
        source='role.name',
        read_only=True
    )

    class Meta:
        model = ProjectAssignment

        fields = [
            'id',
            'project',
            'project_name',
            'project_code',
            'role_name',
            'is_active',
            'assigned_at',
            'notes',
        ]

        read_only_fields = fields





class ProjectSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = [
            'id',
            'project_code',
            'name',
            'status',
            'progress',
            'location',
        ]


class ProjectAssignmentSerializer(serializers.ModelSerializer):
    project = ProjectSummarySerializer(read_only=True)
    role = serializers.StringRelatedField()

    class Meta:
        model = ProjectAssignment
        fields = [
            'id',
            'project',
            'role',
            'assigned_at',
            'is_active',
            'notes',
        ]


class UserRolesPermissionsSerializer(serializers.ModelSerializer):
    roles = serializers.StringRelatedField(many=True, read_only=True)
    permissions = serializers.SerializerMethodField()

    project_assignments = ProjectAssignmentSerializer(
        many=True,
        read_only=True
    )

    class Meta:
        model = User
        fields = [
            'roles',
            'permissions',
            'project_assignments',
        ]

    def get_permissions(self, obj):
        return sorted(get_user_permissions(obj))




class ClientSummarySerializer(serializers.ModelSerializer):
    username = serializers.CharField(
        source='user.username',
        read_only=True
    )
    email = serializers.EmailField(
        source='user.email',
        read_only=True
    )

    class Meta:
        model = Client
        fields = [
            'id',
            'username',
            'email',
            'company_name',
            'address',
            'city',
            'state',
            'country',
            'access_status',
            'is_active',
        ]


class ProjectSerializer(serializers.ModelSerializer):
    client = ClientSummarySerializer(read_only=True)

    class Meta:
        model = Project
        fields = [
            'id',
            'project_code',
            'name',
            'client',
            'description',
            'location',
            'start_date',
            'expected_end_date',
            'status',
            'progress',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields




class AssignedUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'first_name',
            'last_name',
        ]


class ProgressUpdateSerializer(serializers.ModelSerializer):
    updated_by = serializers.CharField(
        source='updated_by.username',
        read_only=True,
        allow_null=True
    )

    class Meta:
        model = ProgressUpdate
        fields = [
            'id',
            'progress',
            'remarks',
            'updated_by',
            'update_date',
            'created_at',
        ]


class ProjectStageSerializer(serializers.ModelSerializer):
    project = ProjectSummarySerializer(read_only=True)

    assigned_users = AssignedUserSerializer(
        many=True,
        read_only=True
    )

    progress_updates = ProgressUpdateSerializer(
        many=True,
        read_only=True
    )

    class Meta:
        model = ProjectStage
        fields = [
            'id',
            'project',
            'name',
            'description',
            'assigned_users',
            'start_date',
            'end_date',
            'progress',
            'status',
            'order',
            'client_visible',
            'progress_updates',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields



# --------------------------------------------------
# TASK SERIALIZERS
# --------------------------------------------------

class TaskSerializer(serializers.ModelSerializer):

    project = ProjectSummarySerializer(read_only=True)

    stage = serializers.PrimaryKeyRelatedField(
        queryset=ProjectStage.objects.all(),
        required=False,
        allow_null=True
    )

    assigned_to = AssignedUserSerializer(
        read_only=True
    )

    assigned_to_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(is_active=True),
        source='assigned_to',
        write_only=True,
        required=False,
        allow_null=True
    )

    class Meta:
        model = Task

        fields = [
            'id',
            'project',
            'stage',
            'title',
            'description',
            'assigned_to',
            'assigned_to_id',
            'priority',
            'status',
            'progress',
            'start_date',
            'due_date',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'project',
            'created_at',
            'updated_at',
        ]

    def validate(self, attrs):

        stage = attrs.get(
            'stage',
            getattr(self.instance, 'stage', None)
        )

        assigned_to = attrs.get(
            'assigned_to',
            getattr(self.instance, 'assigned_to', None)
        )

        if stage:

            project = (
                self.context.get('project')
                or getattr(self.instance, 'project', None)
            )

            if project and stage.project_id != project.id:
                raise serializers.ValidationError({
                    'stage': 'Selected stage does not belong to this project.'
                })

        if assigned_to:

            project = (
                self.context.get('project')
                or getattr(self.instance, 'project', None)
            )

            if project:
                is_assigned = ProjectAssignment.objects.filter(
                    project=project,
                    user=assigned_to,
                    is_active=True
                ).exists()

                if not is_assigned:
                    raise serializers.ValidationError({
                        'assigned_to_id': 'Selected user is not an active staff member of this project.'
                    })

        start_date = attrs.get(
            'start_date',
            getattr(self.instance, 'start_date', None)
        )

        due_date = attrs.get(
            'due_date',
            getattr(self.instance, 'due_date', None)
        )

        if start_date and due_date and start_date > due_date:
            raise serializers.ValidationError({
                'due_date': 'Due date cannot be earlier than start date.'
            })

        return attrs

    def validate_progress(self, value):

        if not 0 <= value <= 100:
            raise serializers.ValidationError(
                'Progress must be between 0 and 100.'
            )

        return value


# --------------------------------------------------
# TASK PROGRESS UPDATE SERIALIZER
# --------------------------------------------------

class TaskProgressUpdateSerializer(serializers.ModelSerializer):

    updated_by = serializers.CharField(
        source='updated_by.username',
        read_only=True,
        allow_null=True
    )

    class Meta:
        model = TaskProgressUpdate

        fields = [
            'id',
            'progress',
            'remarks',
            'updated_by',
            'update_date',
            'created_at',
        ]

        read_only_fields = [
            'id',
            'updated_by',
            'created_at',
        ]

    def validate_progress(self, value):

        if not 0 <= value <= 100:
            raise serializers.ValidationError(
                'Progress must be between 0 and 100.'
            )

        return value



# --------------------------------------------------
# DOCUMENT SERIALIZER
# --------------------------------------------------

class DocumentSerializer(serializers.ModelSerializer):

    project_name = serializers.CharField(
        source='project.name',
        read_only=True
    )

    stage_name = serializers.CharField(
        source='stage.name',
        read_only=True,
        allow_null=True
    )

    task_title = serializers.CharField(
        source='task.title',
        read_only=True,
        allow_null=True
    )

    uploaded_by = serializers.CharField(
        source='uploaded_by.username',
        read_only=True,
        allow_null=True
    )

    class Meta:
        model = Document

        fields = [
            'id',
            'project',
            'project_name',
            'stage',
            'stage_name',
            'task',
            'task_title',
            'title',
            'document_type',
            'file',
            'description',
            'uploaded_by',
            'client_visible',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'project',
            'uploaded_by',
            'created_at',
            'updated_at',
        ]



class MediaSerializer(serializers.ModelSerializer):
    project_name = serializers.CharField(
        source='project.name',
        read_only=True
    )

    stage_name = serializers.CharField(
        source='stage.name',
        read_only=True,
        allow_null=True
    )

    task_title = serializers.CharField(
        source='task.title',
        read_only=True,
        allow_null=True
    )

    uploaded_by = serializers.CharField(
        source='uploaded_by.username',
        read_only=True,
        allow_null=True
    )

    class Meta:
        model = Media
        fields = [
            'id',
            'project',
            'project_name',
            'stage',
            'stage_name',
            'task',
            'task_title',
            'daily_report',
            'allowed_roles',
            'title',
            'media_type',
            'file',
            'description',
            'uploaded_by',
            'client_visible',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'project',
            'uploaded_by',
            'created_at',
            'updated_at',
        ]


class MessageSerializer(serializers.ModelSerializer):

    project_name = serializers.CharField(
        source='project.name',
        read_only=True
    )

    sender_username = serializers.CharField(
        source='sender.username',
        read_only=True
    )

    class Meta:
        model = Message

        fields = [
            'id',
            'project',
            'project_name',
            'sender',
            'sender_username',
            'message',
            'attachment',
            'sent_at',
            'is_read',
            'is_active',
        ]

        read_only_fields = [
            'id',
            'project',
            'sender',
            'sent_at',
            'is_read',
            'is_active',
        ]



class MessageReadSerializer(serializers.ModelSerializer):
    username = serializers.CharField(
        source='user.username',
        read_only=True
    )

    class Meta:
        model = MessageRead
        fields = [
            'id',
            'message',
            'user',
            'username',
            'is_read',
            'read_at',
        ]
        read_only_fields = fields


from communication.models import ProjectChatAccess


class ProjectChatAccessSerializer(serializers.ModelSerializer):
    username = serializers.CharField(
        source='user.username',
        read_only=True
    )

    granted_by_username = serializers.CharField(
        source='granted_by.username',
        read_only=True,
        allow_null=True
    )

    class Meta:
        model = ProjectChatAccess
        fields = [
            'id',
            'project',
            'user',
            'username',
            'granted_by',
            'granted_by_username',
            'granted_at',
            'is_active',
        ]

        read_only_fields = [
            'id',
            'project',
            'granted_by',
            'granted_at',
        ]


class IssueSerializer(serializers.ModelSerializer):

    project_name = serializers.CharField(
        source='project.name',
        read_only=True
    )

    stage_name = serializers.CharField(
        source='stage.name',
        read_only=True,
        allow_null=True
    )

    reported_by_username = serializers.CharField(
        source='reported_by.username',
        read_only=True,
        allow_null=True
    )

    assigned_to_username = serializers.CharField(
        source='assigned_to.username',
        read_only=True,
        allow_null=True
    )

    class Meta:
        model = Issue

        fields = [
            'id',
            'project',
            'project_name',
            'stage',
            'stage_name',
            'title',
            'description',
            'issue_type',
            'priority',
            'status',
            'reported_by',
            'reported_by_username',
            'assigned_to',
            'assigned_to_username',
            'due_date',
            'resolution',
            'resolved_at',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'project',
            'reported_by',
            'resolved_at',
            'created_at',
            'updated_at',
        ]


class IssueUpdateSerializer(serializers.ModelSerializer):

    updated_by_username = serializers.CharField(
        source='updated_by.username',
        read_only=True,
        allow_null=True
    )

    class Meta:
        model = IssueUpdate
        fields = [
            'id',
            'issue',
            'status',
            'remarks',
            'updated_by',
            'updated_by_username',
            'update_date',
            'created_at',
        ]

        read_only_fields = [
            'id',
            'issue',
            'updated_by',
            'update_date',
            'created_at',
        ]



class ResourceSerializer(serializers.ModelSerializer):

    project_name = serializers.CharField(
        source='project.name',
        read_only=True
    )

    total_value = serializers.DecimalField(
        max_digits=24,
        decimal_places=2,
        read_only=True
    )

    is_low_stock = serializers.BooleanField(
        read_only=True
    )

    class Meta:
        model = Resource

        fields = [
            'id',
            'project',
            'project_name',
            'name',
            'resource_type',
            'description',
            'unit',
            'quantity',
            'opening_quantity',
            'minimum_stock',
            'unit_cost',
            'total_value',
            'is_low_stock',
            'supplier',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'opening_quantity',
            'created_at',
            'updated_at',
        ]
        extra_kwargs = {
            'project': {'required': False}
        }

    def validate_quantity(self, value):

        if self.instance is not None:
            raise serializers.ValidationError(
                'Use Stock In, Stock Out or Adjustment API to change resource quantity.'
            )

        if value < 0:
            raise serializers.ValidationError(
                'Quantity cannot be negative.'
            )

        return value

    def validate_minimum_stock(self, value):

        if value < 0:
            raise serializers.ValidationError(
                'Minimum stock cannot be negative.'
            )

        return value

    def validate_unit_cost(self, value):

        if value < 0:
            raise serializers.ValidationError(
                'Unit cost cannot be negative.'
            )

        return value



class ResourceUpdateSerializer(serializers.ModelSerializer):

    project_name = serializers.CharField(
        source='project.name',
        read_only=True
    )
    total_value = serializers.DecimalField(
        max_digits=24,
        decimal_places=2,
        read_only=True
    )
    is_low_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = Resource
        fields = [
            'id',
            'project',
            'project_name',
            'name',
            'resource_type',
            'description',
            'unit',
            'quantity',
            'opening_quantity',
            'minimum_stock',
            'unit_cost',
            'total_value',
            'is_low_stock',
            'supplier',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'project',
            'project_name',
            'quantity',
            'opening_quantity',
            'total_value',
            'is_low_stock',
            'created_at',
            'updated_at',
        ]

    def validate_minimum_stock(self, value):
        if value < 0:
            raise serializers.ValidationError(
                'Minimum stock cannot be negative.'
            )
        return value

    def validate_unit_cost(self, value):
        if value < 0:
            raise serializers.ValidationError(
                'Unit cost cannot be negative.'
            )
        return value



class ResourceTransactionSerializer(serializers.ModelSerializer):

    resource_name = serializers.CharField(
        source='resource.name',
        read_only=True
    )

    created_by_username = serializers.CharField(
        source='created_by.username',
        read_only=True
    )

    class Meta:
        model = ResourceTransaction

        fields = [
            'id',
            'resource',
            'resource_name',
            'transaction_type',
            'quantity',
            'affects_stock',
            'transaction_date',
            'remarks',
            'created_by',
            'created_by_username',
            'created_at',
        ]

        read_only_fields = [
            'id',
            'resource',
            'resource_name',
            'affects_stock',
            'created_by',
            'created_by_username',
            'created_at',
        ]

    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError(
                'Quantity must be greater than zero.'
            )
        return value




# --------------------------------------------------
# BILLING - INVOICE ITEM SERIALIZER
# --------------------------------------------------

class InvoiceItemSerializer(serializers.ModelSerializer):

    class Meta:
        model = InvoiceItem

        fields = [
            'id',
            'invoice',
            'description',
            'quantity',
            'unit_price',
            'amount',
        ]

        read_only_fields = [
            'id',
            'invoice',
            'amount',
        ]

    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError(
                'Quantity must be greater than zero.'
            )
        return value

    def validate_unit_price(self, value):
        if value < 0:
            raise serializers.ValidationError(
                'Unit price cannot be negative.'
            )
        return value


# --------------------------------------------------
# BILLING - PAYMENT SERIALIZER
# --------------------------------------------------

class PaymentSerializer(serializers.ModelSerializer):

    received_by_username = serializers.CharField(
        source='received_by.username',
        read_only=True
    )

    class Meta:
        model = Payment

        fields = [
            'id',
            'invoice',
            'amount',
            'payment_date',
            'payment_method',
            'transaction_reference',
            'notes',
            'received_by',
            'received_by_username',
            'created_at',
        ]

        read_only_fields = [
            'id',
            'invoice',
            'received_by',
            'created_at',
        ]

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError(
                'Payment amount must be greater than zero.'
            )
        return value


# --------------------------------------------------
# BILLING - INVOICE SERIALIZER
# --------------------------------------------------

class InvoiceSerializer(serializers.ModelSerializer):

    project_name = serializers.CharField(
        source='project.name',
        read_only=True
    )

    client_name = serializers.CharField(
        source='client.user.username',
        read_only=True
    )

    created_by_username = serializers.CharField(
        source='created_by.username',
        read_only=True
    )

    items = InvoiceItemSerializer(
        many=True,
        read_only=True
    )

    payments = PaymentSerializer(
        many=True,
        read_only=True
    )

    class Meta:
        model = Invoice

        fields = [
            'id',
            'project',
            'project_name',
            'client',
            'client_name',
            'invoice_number',
            'invoice_date',
            'due_date',
            'description',
            'subtotal',
            'tax_percentage',
            'tax_amount',
            'discount',
            'total_amount',
            'amount_paid',
            'balance_due',
            'status',
            'created_by',
            'created_by_username',
            'created_at',
            'updated_at',
            'items',
            'payments',
        ]

        read_only_fields = [
            'id',
            'project',
            'client',
            'subtotal',
            'tax_amount',
            'total_amount',
            'amount_paid',
            'balance_due',
            'created_by',
            'created_at',
            'updated_at',
            'status',
        ]

    def validate_discount(self, value):
        if value < 0:
            raise serializers.ValidationError(
                'Discount cannot be negative.'
            )
        return value

    def validate_tax_percentage(self, value):
        if value < 0 or value > 100:
            raise serializers.ValidationError(
                'Tax percentage must be between 0 and 100.'
            )
        return value



class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = [
            "id",
            "title",
            "message",
            "notification_type",
            "is_read",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "title",
            "message",
            "notification_type",
            "created_at",
        ]



class DailySiteReportSerializer(serializers.ModelSerializer):

    project_name = serializers.CharField(
        source='project.name',
        read_only=True
    )

    stage_name = serializers.CharField(
        source='stage.name',
        read_only=True,
        allow_null=True
    )

    submitted_by_name = serializers.CharField(
        source='submitted_by.username',
        read_only=True,
        allow_null=True
    )

    class Meta:
        model = DailySiteReport

        fields = [
            'id',
            'project',
            'project_name',
            'stage',
            'stage_name',
            'report_date',
            'work_completed',
            'progress',
            'workers_count',
            'weather',
            'site_conditions',
            'issues',
            'remarks',
            'submitted_by',
            'submitted_by_name',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'submitted_by',
            'submitted_by_name',
            'created_at',
            'updated_at',
        ]

    def validate(self, attrs):

        project = attrs.get(
            'project',
            getattr(self.instance, 'project', None)
        )

        stage = attrs.get(
            'stage',
            getattr(self.instance, 'stage', None)
        )

        work_completed = attrs.get(
            'work_completed',
            getattr(self.instance, 'work_completed', '')
        )

        if stage and project and stage.project_id != project.id:
            raise serializers.ValidationError({
                'stage': 'The selected stage must belong to this project.'
            })

        if not work_completed or not work_completed.strip():
            raise serializers.ValidationError({
                'work_completed': 'Please describe the work completed.'
            })

        return attrs


class ProjectAssignmentSerializer(serializers.ModelSerializer):

    project_name = serializers.CharField(
        source='project.name',
        read_only=True
    )

    username = serializers.CharField(
        source='user.username',
        read_only=True
    )

    role_name = serializers.CharField(
        source='role.name',
        read_only=True
    )

    class Meta:
        model = ProjectAssignment

        fields = [
            'id',
            'project',
            'project_name',
            'user',
            'username',
            'role',
            'role_name',
            'assigned_at',
            'is_active',
            'notes',
        ]

        read_only_fields = [
            'id',
            'assigned_at',
        ]




class UserManagementSerializer(serializers.ModelSerializer):

    roles = serializers.PrimaryKeyRelatedField(
        queryset=Role.objects.all(),
        many=True,
        required=False
    )

    role_names = serializers.StringRelatedField(
        source='roles',
        many=True,
        read_only=True
    )

    password = serializers.CharField(
        write_only=True,
        required=False,
        min_length=8
    )

    class Meta:
        model = User

        fields = [
            'id',
            'username',
            'first_name',
            'last_name',
            'email',
            'phone',
            'profile_photo',
            'is_active',
            'roles',
            'role_names',
            'password',
            'date_joined',
        ]

        read_only_fields = [
            'id',
            'date_joined',
        ]

    def validate_email(self, value):

        if value:
            queryset = User.objects.filter(
                email__iexact=value
            )

            if self.instance:
                queryset = queryset.exclude(
                    pk=self.instance.pk
                )

            if queryset.exists():
                raise serializers.ValidationError(
                    'This email address is already registered.'
                )

        return value

    def create(self, validated_data):

        roles = validated_data.pop('roles', [])
        password = validated_data.pop('password', None)

        if not password:
            raise serializers.ValidationError({
                'password': 'Password is required.'
            })

        user = User.objects.create_user(
            password=password,
            **validated_data
        )

        user.roles.set(roles)

        return user

    def update(self, instance, validated_data):

        roles = validated_data.pop('roles', None)
        password = validated_data.pop('password', None)

        for attribute, value in validated_data.items():
            setattr(instance, attribute, value)

        if password:
            instance.set_password(password)

        instance.save()

        if roles is not None:
            instance.roles.set(roles)

        return instance



class ClientManagementSerializer(serializers.ModelSerializer):

    # User information
    username = serializers.CharField(
        source='user.username',
        read_only=True
    )

    first_name = serializers.CharField(
        source='user.first_name',
        read_only=True
    )

    last_name = serializers.CharField(
        source='user.last_name',
        read_only=True
    )

    email = serializers.EmailField(
        source='user.email',
        read_only=True
    )

    phone = serializers.CharField(
        source='user.phone',
        read_only=True
    )

    approved_by_name = serializers.CharField(
        source='approved_by.username',
        read_only=True,
        allow_null=True
    )

    class Meta:
        model = Client
        fields = [
            'id',
            'user',
            'username',
            'first_name',
            'last_name',
            'email',
            'phone',
            'profile_photo',
            'company_name',
            'address',
            'city',
            'state',
            'country',
            'access_status',
            'approved_at',
            'approved_by',
            'approved_by_name',
            'created_at',
            'updated_at',
            'is_active',
        ]

        read_only_fields = [
            'id',
            'approved_at',
            'approved_by',
            'created_at',
            'updated_at',
        ]



class ActivityLogSerializer(serializers.ModelSerializer):

    user_name = serializers.SerializerMethodField()
    project_name = serializers.SerializerMethodField()
    action_display = serializers.CharField(
        source='get_action_display',
        read_only=True
    )

    class Meta:
        model = ActivityLog
        fields = [
            'id',
            'user',
            'user_name',
            'action',
            'action_display',
            'description',
            'project',
            'project_name',
            'ip_address',
            'created_at',
        ]

        read_only_fields = fields

    def get_user_name(self, obj):
        if obj.user:
            return obj.user.username
        return 'System'

    def get_project_name(self, obj):
        if obj.project:
            return obj.project.name
        return None




class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):

    def validate(self, attrs):
        username = attrs.get('username', '')

        if '@' in username:
            from django.contrib.auth import get_user_model

            User = get_user_model()

            user = User.objects.filter(email__iexact=username).first()

            if user:
                attrs['username'] = user.get_username()

        return super().validate(attrs)