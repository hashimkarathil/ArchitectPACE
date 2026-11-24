
import os

from django import forms
from django.core.exceptions import ValidationError

from identity.models import Role
from accounts.permissions import ROLE_PERMISSIONS

from .models import Media


class MediaForm(forms.ModelForm):

    MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB

    allowed_roles = forms.ModelMultipleChoiceField(
        queryset=Role.objects.none(),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label='Roles Allowed to Access This Media',
        help_text=(
            'Select the roles that can view, edit and delete this media. '
            'Your own roles will be included automatically.'
        )
    )

    class Meta:
        model = Media

        fields = [
            'stage',
            'task',
            'daily_report',
            'title',
            'media_type',
            'file',
            'description',
            'client_visible',
            'allowed_roles',
        ]

        widgets = {
            'description': forms.Textarea(
                attrs={'rows': 3}
            ),
        }

    def __init__(self, *args, project=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.project = project

        # Only roles with manage_media permission can be assigned.
        allowed_role_names = [
            role_name
            for role_name, permissions in ROLE_PERMISSIONS.items()
            if 'manage_media' in permissions
            and role_name != 'Admin'
        ]

        self.fields['allowed_roles'].queryset = Role.objects.filter(
            name__in=allowed_role_names
        ).order_by('name')

        # Restrict related dropdowns to this project.
        if project is not None:

            self.fields['stage'].queryset = (
                self.fields['stage'].queryset.filter(
                    project=project
                )
            )

            self.fields['task'].queryset = (
                self.fields['task'].queryset.filter(
                    project=project
                )
            )

            self.fields['daily_report'].queryset = (
                self.fields['daily_report'].queryset.filter(
                    project=project
                )
            )

    def clean_file(self):

        uploaded_file = self.cleaned_data.get('file')

        if not uploaded_file:
            return uploaded_file

        # File size validation.
        if uploaded_file.size > self.MAX_FILE_SIZE:
            raise ValidationError(
                'File size must not exceed 50 MB.'
            )

        media_type = self.cleaned_data.get('media_type')

        extension = os.path.splitext(
            uploaded_file.name
        )[1].lower()

        # Allowed extensions for each media type.
        allowed_extensions = {

            'photo': (
                '.jpg',
                '.jpeg',
                '.png',
                '.webp',
            ),

            '2d_drawing': (
                '.jpg',
                '.jpeg',
                '.png',
                '.webp',
            ),

            'video': (
                '.mp4',
                '.webm',
                '.mov',
            ),

            '3d_image': (
                '.jpg',
                '.jpeg',
                '.png',
                '.webp',
            ),

            '3d_model': (
                '.glb',
                '.gltf',
            ),
        }

        allowed = allowed_extensions.get(media_type, ())

        if extension not in allowed:
            raise ValidationError(
                'Unsupported file extension for the selected media type.'
            )

        return uploaded_file

    def clean(self):

        cleaned_data = super().clean()

        if self.project is None:
            return cleaned_data

        stage = cleaned_data.get('stage')
        task = cleaned_data.get('task')
        daily_report = cleaned_data.get('daily_report')

        if stage and stage.project_id != self.project.pk:
            self.add_error(
                'stage',
                'Select a stage belonging to this project.'
            )

        if task and task.project_id != self.project.pk:
            self.add_error(
                'task',
                'Select a task belonging to this project.'
            )

        if daily_report and daily_report.project_id != self.project.pk:
            self.add_error(
                'daily_report',
                'Select a daily report belonging to this project.'
            )

        return cleaned_data
