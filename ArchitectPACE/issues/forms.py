
from django import forms

from .models import Issue
from stages.models import ProjectStage
from identity.models import User


class IssueForm(forms.ModelForm):

    class Meta:
        model = Issue

        fields = [
            'title',
            'description',
            'issue_type',
            'priority',
            'stage',
            'assigned_to',
            'due_date',
        ]

        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter issue title',
            }),

            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Describe the issue in detail',
            }),

            'issue_type': forms.Select(attrs={
                'class': 'form-select',
            }),

            'priority': forms.Select(attrs={
                'class': 'form-select',
            }),

            'stage': forms.Select(attrs={
                'class': 'form-select',
            }),

            'assigned_to': forms.Select(attrs={
                'class': 'form-select',
            }),

            'due_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
            }),
        }

    def __init__(self, *args, project=None, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields['stage'].required = False
        self.fields['assigned_to'].required = False
        self.fields['due_date'].required = False

        self.fields['stage'].queryset = ProjectStage.objects.none()

        if project:
            self.fields['stage'].queryset = ProjectStage.objects.filter(
                project=project
            )

        self.fields['stage'].empty_label = 'Select project stage'

        self.fields['assigned_to'].queryset = User.objects.filter(
            is_active=True,
            roles__name__in=[
                'Admin',
                'Architect',
                'Civil Engineer',
                'Project Manager',
                'Site Manager',
                'Site Engineer',
                'Accountant',
                'Employee',
            ]
        ).distinct().order_by('username')

        self.fields['assigned_to'].empty_label = 'Unassigned'
