
from django import forms

from .models import Resource, ResourceTransaction


class ResourceForm(forms.ModelForm):

    class Meta:
        model = Resource

        fields = [
            'name',
            'resource_type',
            'description',
            'unit',
            'quantity',
            'minimum_stock',
            'unit_cost',
            'supplier',
        ]

        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. Cement'
            }),

            'resource_type': forms.Select(attrs={
                'class': 'form-select'
            }),

            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3
            }),

            'unit': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. Bags, Kg, Pieces'
            }),

            'quantity': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0',
                'step': '0.01'
            }),

            'minimum_stock': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0',
                'step': '0.01'
            }),

            'unit_cost': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0',
                'step': '0.01'
            }),

            'supplier': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Supplier name'
            }),
        }




class ResourceUpdateForm(forms.ModelForm):

    class Meta:
        model = Resource

        fields = [
            'name',
            'resource_type',
            'description',
            'unit',
            'minimum_stock',
            'unit_cost',
            'supplier',
        ]

        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. Cement'
            }),

            'resource_type': forms.Select(attrs={
                'class': 'form-select'
            }),

            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3
            }),

            'unit': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. Bags, Kg, Pieces'
            }),

            'minimum_stock': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0',
                'step': '0.01'
            }),

            'unit_cost': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0',
                'step': '0.01'
            }),

            'supplier': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Supplier name'
            }),
        }



class ResourceTransactionForm(forms.ModelForm):

    class Meta:
        model = ResourceTransaction

        fields = [
            'transaction_type',
            'quantity',
            'transaction_date',
            'remarks',
        ]

        widgets = {
            'transaction_type': forms.Select(attrs={
                'class': 'form-select'
            }),

            'quantity': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0.01',
                'step': '0.01'
            }),

            'transaction_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),

            'remarks': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Enter transaction remarks'
            }),
        }

    def clean_quantity(self):
        quantity = self.cleaned_data.get('quantity')

        if quantity is not None and quantity <= 0:
            raise forms.ValidationError(
                'Quantity must be greater than zero.'
            )

        return quantity
