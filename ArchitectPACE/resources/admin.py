from django import forms
from django.contrib import admin

from .models import Resource, ResourceTransaction


@admin.register(Resource)
class ResourceAdmin(admin.ModelAdmin):

    list_display = (
        'name',
        'project',
        'resource_type',
        'unit',
        'quantity',
        'minimum_stock',
        'unit_cost',
        'total_value',
        'supplier',
        'stock_status',
        'updated_at',
    )

    list_filter = (
        'resource_type',
        'project',
        'supplier',
    )

    search_fields = (
        'name',
        'description',
        'project__name',
        'project__project_code',
        'supplier',
    )

    ordering = (
        'name',
    )

    @admin.display(description='Stock Status')
    def stock_status(self, obj):
        if obj.is_low_stock:
            return 'Low Stock'

        return 'Available'


class ResourceTransactionForm(forms.ModelForm):

    class Meta:
        model = ResourceTransaction
        fields = '__all__'

    def clean(self):
        cleaned_data = super().clean()

        resource = cleaned_data.get('resource')
        transaction_type = cleaned_data.get('transaction_type')
        quantity = cleaned_data.get('quantity')

        if (
            resource
            and transaction_type == 'issued'
            and quantity
            and quantity > resource.quantity
        ):
            raise forms.ValidationError(
                f"Insufficient stock. Available: "
                f"{resource.quantity} {resource.unit}"
            )

        return cleaned_data

@admin.register(ResourceTransaction)
class ResourceTransactionAdmin(admin.ModelAdmin):

    form = ResourceTransactionForm

    list_display = (
        'resource',
        'transaction_type',
        'quantity',
        'transaction_date',
        'created_by',
        'created_at',
    )

    list_filter = (
        'transaction_type',
        'transaction_date',
        'resource__project',
    )

    search_fields = (
        'resource__name',
        'resource__project__name',
        'remarks',
        'created_by__username',
    )

    ordering = (
        '-transaction_date',
        '-created_at',
    )