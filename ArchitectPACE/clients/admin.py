
from django.contrib import admin, messages
from django.conf import settings
from django.core.mail import send_mail
from django.urls import reverse
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.contrib.auth.tokens import default_token_generator

from .models import Client, ClientPasswordResetRequest


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):

    list_display = (
        'user',
        'company_name',
        'city',
        'state',
        'country',
        'access_status',
        'is_active',
        'approved_at',
        'approved_by',
        'created_at',
    )

    list_filter = (
        'access_status',
        'is_active',
        'state',
        'country',
    )

    search_fields = (
        'user__username',
        'user__email',
        'user__phone',
        'company_name',
        'city',
    )

    list_select_related = ('user', 'approved_by')
    readonly_fields = ('approved_at', 'approved_by', 'created_at', 'updated_at')
    ordering = ('-created_at',)

    actions = ('approve_clients', 'revoke_client_access')

    @admin.action(description='Approve selected clients')
    def approve_clients(self, request, queryset):

        count = 0

        for client in queryset:
            client.access_status = 'approved'
            client.approved_at = timezone.now()
            client.approved_by = request.user

            client.save(update_fields=[
                'access_status',
                'approved_at',
                'approved_by',
                'updated_at',
            ])

            count += 1

        self.message_user(
            request,
            f'{count} client(s) approved successfully.',
            messages.SUCCESS
        )

    @admin.action(description='Revoke access for selected clients')
    def revoke_client_access(self, request, queryset):

        count = queryset.update(access_status='revoked')

        self.message_user(
            request,
            f'Access revoked for {count} client(s).',
            messages.WARNING
        )


@admin.register(ClientPasswordResetRequest)
class ClientPasswordResetRequestAdmin(admin.ModelAdmin):

    list_display = (
        'client',
        'get_client_email',
        'status',
        'requested_at',
        'reviewed_at',
        'reviewed_by',
        'email_sent_at',
    )

    list_filter = (
        'status',
        'requested_at',
        'reviewed_at',
    )

    search_fields = (
        'client__user__username',
        'client__user__email',
        'client__company_name',
    )

    list_select_related = ('client', 'client__user', 'reviewed_by')

    readonly_fields = (
        'client',
        'status',
        'requested_at',
        'reviewed_at',
        'reviewed_by',
        'email_sent_at',
    )

    ordering = ('-requested_at',)

    actions = (
        'approve_reset_requests',
        'reject_reset_requests',
    )

    @admin.display(description='Client Email')
    def get_client_email(self, obj):
        return obj.client.user.email

    def has_add_permission(self, request):
        return False

    @admin.action(description='Approve and email password reset link')
    def approve_reset_requests(self, request, queryset):

        approved_count = 0
        failed_count = 0

        for reset_request in queryset.select_related('client__user'):

            if reset_request.status != 'pending':
                continue

            client = reset_request.client
            user = client.user

            if (
                not user.is_active
                or not client.is_active
                or client.access_status != 'approved'
                or not user.email
            ):
                failed_count += 1
                continue

            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)

            reset_path = reverse(
                'client_password_reset_confirm',
                kwargs={
                    'uidb64': uid,
                    'token': token,
                }
            )

            reset_url = request.build_absolute_uri(reset_path)

            subject = 'ArchitectPACE - Password Reset Link'

            message = (
                f'Hello {user.username},\n\n'
                'Your password reset request has been approved by '
                'the ArchitectPACE administrator.\n\n'
                'Use the secure link below to create your new password:\n\n'
                f'{reset_url}\n\n'
                'This link is time-limited and can only be used while '
                'the reset token remains valid.\n\n'
                'If you did not request this password reset, please '
                'contact the ArchitectPACE administrator.\n\n'
                'Regards,\n'
                'ArchitectPACE Team'
            )

            try:
                sent = send_mail(
                    subject,
                    message,
                    settings.DEFAULT_FROM_EMAIL,
                    [user.email],
                    fail_silently=False,
                )

                if sent != 1:
                    failed_count += 1
                    continue

                reset_request.status = 'approved'
                reset_request.reviewed_at = timezone.now()
                reset_request.reviewed_by = request.user
                reset_request.email_sent_at = timezone.now()

                reset_request.save(update_fields=[
                    'status',
                    'reviewed_at',
                    'reviewed_by',
                    'email_sent_at',
                ])

                approved_count += 1

            except Exception as e:
                print(f"PASSWORD RESET EMAIL ERROR: {e}")
                import traceback
                traceback.print_exc()
                failed_count += 1

        if approved_count:
            self.message_user(
                request,
                f'{approved_count} reset link(s) emailed successfully.',
                messages.SUCCESS
            )

        if failed_count:
            self.message_user(
                request,
                f'{failed_count} request(s) could not be processed. '
                'Check the email configuration and client account status.',
                messages.ERROR
            )

    @admin.action(description='Reject selected password reset requests')
    def reject_reset_requests(self, request, queryset):

        count = 0

        for reset_request in queryset.filter(status='pending'):
            reset_request.status = 'rejected'
            reset_request.reviewed_at = timezone.now()
            reset_request.reviewed_by = request.user

            reset_request.save(update_fields=[
                'status',
                'reviewed_at',
                'reviewed_by',
            ])

            count += 1

        self.message_user(
            request,
            f'{count} password reset request(s) rejected.',
            messages.WARNING
        )
