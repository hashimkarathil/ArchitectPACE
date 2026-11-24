
from django.conf import settings
from django.db import models


class Client(models.Model):

    ACCESS_STATUS_CHOICES = [
        ('pending', 'Pending Approval'),
        ('approved', 'Approved'),
        ('revoked', 'Access Revoked'),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='client_profile'
    )

    profile_photo = models.ImageField(
        upload_to='client_profiles/',
        blank=True,
        null=True
    )

    company_name = models.CharField(max_length=200, blank=True)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, default='India')

    access_status = models.CharField(
        max_length=20,
        choices=ACCESS_STATUS_CHOICES,
        default='pending'
    )

    approved_at = models.DateTimeField(null=True, blank=True)

    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_clients'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        if self.company_name:
            return f"{self.user.username} - {self.company_name}"
        return self.user.username


class ClientPasswordResetRequest(models.Model):

    STATUS_CHOICES = [
        ('pending', 'Pending Approval'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('used', 'Already Used'),
    ]

    client = models.ForeignKey(
        Client,
        on_delete=models.CASCADE,
        related_name='password_reset_requests'
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )

    requested_at = models.DateTimeField(auto_now_add=True)

    reviewed_at = models.DateTimeField(null=True, blank=True)

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_client_password_resets'
    )

    email_sent_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.client.user.email} - {self.get_status_display()}"

    class Meta:
        ordering = ['-requested_at']
        verbose_name = 'Client Password Reset Request'
        verbose_name_plural = 'Client Password Reset Requests'
