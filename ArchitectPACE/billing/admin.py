from django import forms
from django.contrib import admin

from .models import Invoice, InvoiceItem, Payment


class InvoiceItemInline(admin.TabularInline):

    model = InvoiceItem

    extra = 1

    readonly_fields = (
        'amount',
    )


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):

    list_display = (
        'invoice_number',
        'project',
        'client',
        'invoice_date',
        'due_date',
        'subtotal',
        'tax_amount',
        'discount',
        'total_amount',
        'amount_paid',
        'balance_due',
        'status',
    )

    list_filter = (
        'status',
        'invoice_date',
        'due_date',
        'project',
    )

    search_fields = (
        'invoice_number',
        'project__name',
        'project__project_code',
        'client__user__username',
        'client__user__email',
        'client__company_name',
    )

    ordering = (
        '-invoice_date',
        '-created_at',
    )

    readonly_fields = (
        'subtotal',
        'tax_amount',
        'total_amount',
        'balance_due',
        'created_at',
        'updated_at',
    )

    inlines = [
        InvoiceItemInline,
    ]


@admin.register(InvoiceItem)
class InvoiceItemAdmin(admin.ModelAdmin):

    list_display = (
        'invoice',
        'description',
        'quantity',
        'unit_price',
        'amount',
    )

    search_fields = (
        'description',
        'invoice__invoice_number',
    )

    readonly_fields = (
        'amount',
    )


class PaymentForm(forms.ModelForm):

    class Meta:
        model = Payment
        fields = '__all__'

    def clean(self):
        cleaned_data = super().clean()

        invoice = cleaned_data.get('invoice')
        amount = cleaned_data.get('amount')

        if invoice and amount:

            if amount > invoice.balance_due:
                raise forms.ValidationError(
                    f"Payment exceeds invoice balance. "
                    f"Balance available: ₹{invoice.balance_due}"
                )

        return cleaned_data


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    form = PaymentForm

    list_display = (
        'invoice',
        'amount',
        'payment_date',
        'payment_method',
        'transaction_reference',
        'received_by',
        'created_at',
    )

    list_filter = (
        'payment_method',
        'payment_date',
        'invoice__project',
    )

    search_fields = (
        'invoice__invoice_number',
        'invoice__client__user__username',
        'invoice__client__company_name',
        'transaction_reference',
        'notes',
        'received_by__username',
    )

    ordering = (
        '-payment_date',
        '-created_at',
    )