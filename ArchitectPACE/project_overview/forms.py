
from django import forms

from .models import (
    ProjectOverview,
    BuildingDetails,
    RoadDetails,
    BridgeDetails,
    RenovationDetails,
    LandscapingDetails,
)


class ProjectOverviewForm(forms.ModelForm):

    class Meta:
        model = ProjectOverview
        fields = [
            'project_type',
            'overview_description',
            'project_scope',
            'site_area_sqm',
            'structural_system',
            'foundation_type',
            'construction_method',
            'client_visible',
        ]

        widgets = {
            'project_type': forms.Select(
                attrs={'class': 'form-select'}
            ),
            'overview_description': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 3}
            ),
            'project_scope': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 3}
            ),
            'site_area_sqm': forms.NumberInput(
                attrs={'class': 'form-control', 'step': '0.01'}
            ),
            'structural_system': forms.TextInput(
                attrs={'class': 'form-control'}
            ),
            'foundation_type': forms.TextInput(
                attrs={'class': 'form-control'}
            ),
            'construction_method': forms.TextInput(
                attrs={'class': 'form-control'}
            ),
            'client_visible': forms.CheckboxInput(
                attrs={'class': 'form-check-input'}
            ),
        }


class BuildingDetailsForm(forms.ModelForm):

    class Meta:
        model = BuildingDetails
        exclude = ['overview']

        widgets = {
            'unit_types': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 3}
            ),
            'amenities': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 3}
            ),
        }


class RoadDetailsForm(forms.ModelForm):

    class Meta:
        model = RoadDetails
        exclude = ['overview']

        widgets = {
            'drainage_details': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 3}
            ),
            'culvert_details': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 3}
            ),
        }


class BridgeDetailsForm(forms.ModelForm):

    class Meta:
        model = BridgeDetails
        exclude = ['overview']

        widgets = {
            'additional_details': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 3}
            ),
        }


class RenovationDetailsForm(forms.ModelForm):

    class Meta:
        model = RenovationDetails
        exclude = ['overview']

        widgets = {
            'scope_of_work': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 4}
            ),
        }


class LandscapingDetailsForm(forms.ModelForm):

    class Meta:
        model = LandscapingDetails
        exclude = ['overview']

        widgets = {
            'pathway_details': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 3}
            ),
            'planting_details': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 3}
            ),
            'irrigation_details': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 3}
            ),
        }


# Project type to corresponding detail form
DETAIL_FORMS = {
    'building': BuildingDetailsForm,
    'apartment': BuildingDetailsForm,
    'commercial': BuildingDetailsForm,
    'industrial': BuildingDetailsForm,
    'road': RoadDetailsForm,
    'bridge': BridgeDetailsForm,
    'renovation': RenovationDetailsForm,
    'landscaping': LandscapingDetailsForm,
}
