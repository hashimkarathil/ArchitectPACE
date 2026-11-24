from django import forms
from .models import Invoice, InvoiceItem
from .models import Payment


class InvoiceForm(forms.ModelForm):

    class Meta:

        model = Invoice

        fields = [
            'invoice_number',
            'invoice_date',
            'due_date',
            'description',
            'tax_percentage',
            'discount',
        ]

        widgets = {

            'invoice_number': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'INV-001',
                }
            ),

            'invoice_date': forms.DateInput(
                attrs={
                    'class': 'form-control',
                    'type': 'date',
                }
            ),

            'due_date': forms.DateInput(
                attrs={
                    'class': 'form-control',
                    'type': 'date',
                }
            ),

            'description': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 3,
                    'placeholder': 'Invoice description',
                }
            ),

            'tax_percentage': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'step': '0.01',
                    'min': '0',
                }
            ),

            'discount': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'step': '0.01',
                    'min': '0',
                }
            ),
        }


class InvoiceItemForm(forms.ModelForm):

    class Meta:

        model = InvoiceItem

        fields = [
            'description',
            'quantity',
            'unit_price',
        ]

        widgets = {

            'description': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Item description',
                }
            ),

            'quantity': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'step': '0.01',
                    'min': '0',
                }
            ),

            'unit_price': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'step': '0.01',
                    'min': '0',
                }
            ),

        }



class PaymentForm(forms.ModelForm):

    class Meta:

        model = Payment

        fields = [
            'amount',
            'payment_date',
            'payment_method',
            'transaction_reference',
            'notes',
        ]

        widgets = {

            'amount': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'step': '0.01',
                    'min': '0.01',
                    'placeholder': 'Enter payment amount',
                }
            ),

            'payment_date': forms.DateInput(
                attrs={
                    'class': 'form-control',
                    'type': 'date',
                }
            ),

            'payment_method': forms.Select(
                attrs={
                    'class': 'form-select',
                }
            ),

            'transaction_reference': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Transaction ID / Reference',
                }
            ),

            'notes': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 3,
                    'placeholder': 'Payment notes',
                }
            ),
        }

    def __init__(self, *args, invoice=None, **kwargs):

        super().__init__(*args, **kwargs)

        self.invoice = invoice

    def clean_amount(self):

        amount = self.cleaned_data['amount']

        if amount <= 0:

            raise forms.ValidationError(
                'Payment amount must be greater than zero.'
            )

        if self.invoice:

            if amount > self.invoice.balance_due:

                raise forms.ValidationError(
                    f'Payment cannot exceed the remaining balance '
                    f'of ₹{self.invoice.balance_due:.2f}.'
                )

        return amount