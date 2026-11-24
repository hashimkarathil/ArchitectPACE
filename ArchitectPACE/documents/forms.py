from django import forms

from .models import Document
from stages.models import ProjectStage
from tasks.models import Task


class DocumentForm(forms.ModelForm):

    class Meta:
        model = Document

        fields = [
            'title',
            'document_type',
            'stage',
            'task',
            'file',
            'description',
            'client_visible',
        ]

        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter document title',
            }),
            'document_type': forms.Select(attrs={
                'class': 'form-select',
            }),
            'stage': forms.Select(attrs={
                'class': 'form-select',
            }),
            'task': forms.Select(attrs={
                'class': 'form-select',
            }),
            'file': forms.ClearableFileInput(attrs={
                'class': 'form-control',
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Optional description',
            }),
            'client_visible': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
            }),
        }

    def __init__(self, *args, project=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.project = project

        if project is not None:
            self.fields['stage'].queryset = (
                ProjectStage.objects.filter(project=project)
            )

            self.fields['task'].queryset = (
                Task.objects.filter(project=project)
            )

    def clean(self):
        cleaned_data = super().clean()

        stage = cleaned_data.get('stage')
        task = cleaned_data.get('task')

        if self.project is not None:

            if stage and stage.project_id != self.project.id:
                self.add_error(
                    'stage',
                    'Select a stage belonging to this project.'
                )

            if task and task.project_id != self.project.id:
                self.add_error(
                    'task',
                    'Select a task belonging to this project.'
                )

            if (
                stage
                and task
                and task.stage_id
                and task.stage_id != stage.id
            ):
                self.add_error(
                    'task',
                    'The selected task belongs to a different stage.'
                )

        return cleaned_data
