
import logging

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.db import transaction
from django.urls import reverse
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from .models import ClientPasswordResetRequest


logger = logging.getLogger(__name__)


class PasswordResetEmailError(Exception):
    """Raised when a client password reset email cannot be sent."""


def approve_and_send_password_reset(reset_request, reviewed_by, http_request):
    """
    Approve a pending client password reset request and send its email.

    The request is marked approved only after the email is sent successfully.
    """

    with transaction.atomic():

        reset_request = (
            ClientPasswordResetRequest.objects
            .select_for_update()
            .select_related('client__user')
            .get(pk=reset_request.pk)
        )

        if reset_request.status != 'pending':
            raise PasswordResetEmailError(
                'This password reset request is no longer pending.'
            )

        client = reset_request.client
        user = client.user

        if (
            not user.is_active
            or not client.is_active
            or client.access_status != 'approved'
            or not user.email
        ):
            raise PasswordResetEmailError(
                'The client account must be active, approved, '
                'and have a valid email address.'
            )

        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)

        reset_path = reverse(
            'client_password_reset_confirm',
            kwargs={
                'uidb64': uid,
                'token': token,
            }
        )

        reset_url = http_request.build_absolute_uri(reset_path)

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

        except Exception as exc:
            logger.exception(
                'Password reset email failed for request %s',
                reset_request.pk
            )
            raise PasswordResetEmailError(
                'Unable to send the password reset email. '
                'Please check the email configuration and try again.'
            ) from exc

        if sent != 1:
            raise PasswordResetEmailError(
                'The password reset email could not be sent. '
                'Please try again.'
            )

        now = timezone.now()

        reset_request.status = 'approved'
        reset_request.reviewed_at = now
        reset_request.reviewed_by = reviewed_by
        reset_request.email_sent_at = now

        reset_request.save(
            update_fields=[
                'status',
                'reviewed_at',
                'reviewed_by',
                'email_sent_at',
            ]
        )

        return reset_request
