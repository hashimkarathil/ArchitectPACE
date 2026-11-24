from django.conf import settings
from django.db import models

from projects.models import Project
from clients.models import Client
from django.utils import timezone


class Invoice(models.Model):

    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('sent', 'Sent'),
        ('partially_paid', 'Partially Paid'),
        ('paid', 'Paid'),
        ('overdue', 'Overdue'),
        ('cancelled', 'Cancelled'),
    ]

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='invoices'
    )

    client = models.ForeignKey(
        Client,
        on_delete=models.CASCADE,
        related_name='invoices'
    )

    invoice_number = models.CharField(
        max_length=50,
        unique=True
    )

    invoice_date = models.DateField()

    due_date = models.DateField()

    description = models.TextField(blank=True)

    subtotal = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    tax_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0
    )

    tax_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    discount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    amount_paid = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    balance_due = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='draft'
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_invoices'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def calculate_totals(self):

        self.tax_amount = (
            self.subtotal * self.tax_percentage
        ) / 100

        self.total_amount = (
            self.subtotal
            + self.tax_amount
            - self.discount
        )

        self.balance_due = (
            self.total_amount
            - self.amount_paid
        )

    def save(self, *args, **kwargs):

        self.calculate_totals()

        today = timezone.localdate()

        if self.amount_paid >= self.total_amount and self.total_amount > 0:
            self.status = 'paid'

        elif self.amount_paid > 0:
            self.status = 'partially_paid'

        elif self.due_date < today and self.total_amount > 0:
            self.status = 'overdue'

        elif self.status not in ['draft', 'sent']:
            self.status = 'sent'

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.invoice_number} - {self.client.user.username}"




class InvoiceItem(models.Model):

    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        related_name='items'
    )

    description = models.CharField(
        max_length=300
    )

    quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=1
    )

    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    def save(self, *args, **kwargs):

        self.amount = self.quantity * self.unit_price

        super().save(*args, **kwargs)

        invoice = self.invoice

        invoice.subtotal = sum(
            item.amount
            for item in invoice.items.all()
        )

        invoice.save()

    def __str__(self):
        return f"{self.description} - {self.invoice.invoice_number}"

class Payment(models.Model):

    PAYMENT_METHOD_CHOICES = [
        ('cash', 'Cash'),
        ('bank_transfer', 'Bank Transfer'),
        ('upi', 'UPI'),
        ('card', 'Card'),
        ('cheque', 'Cheque'),
        ('other', 'Other'),
    ]

    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        related_name='payments'
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    payment_date = models.DateField()

    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES
    )

    transaction_reference = models.CharField(
        max_length=200,
        blank=True
    )

    notes = models.TextField(
        blank=True
    )

    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='received_payments'
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def save(self, *args, **kwargs):

        is_new = self.pk is None

        if is_new:

            current_paid = self.invoice.amount_paid

            new_paid = current_paid + self.amount

            if new_paid > self.invoice.total_amount:
                raise ValueError(
                    f"Payment exceeds invoice balance. "
                    f"Balance available: "
                    f"{self.invoice.balance_due}"
                )

        super().save(*args, **kwargs)

        if is_new:

            invoice = self.invoice

            invoice.amount_paid += self.amount

            invoice.save()

    def __str__(self):
        return (
            f"{self.invoice.invoice_number} - "
            f"{self.amount}"
        )