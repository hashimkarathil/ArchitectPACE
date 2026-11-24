
from django.contrib import admin
from .models import (
    ProjectOverview,
    BuildingDetails,
    RoadDetails,
    BridgeDetails,
    RenovationDetails,
    LandscapingDetails,
)


@admin.register(ProjectOverview)
class ProjectOverviewAdmin(admin.ModelAdmin):
    list_display = (
        'project',
        'project_type',
        'client_visible',
        'updated_at',
    )
    list_filter = ('project_type', 'client_visible')
    search_fields = ('project__name', 'project__project_code')


@admin.register(BuildingDetails)
class BuildingDetailsAdmin(admin.ModelAdmin):
    list_display = (
        'overview',
        'number_of_floors',
        'built_up_area_sqm',
        'total_units',
    )


@admin.register(RoadDetails)
class RoadDetailsAdmin(admin.ModelAdmin):
    list_display = (
        'overview',
        'road_length_km',
        'road_width_m',
        'pavement_type',
    )


@admin.register(BridgeDetails)
class BridgeDetailsAdmin(admin.ModelAdmin):
    list_display = (
        'overview',
        'bridge_length_m',
        'bridge_width_m',
        'number_of_spans',
    )


@admin.register(RenovationDetails)
class RenovationDetailsAdmin(admin.ModelAdmin):
    list_display = (
        'overview',
        'existing_area_sqm',
        'renovation_area_sqm',
    )


@admin.register(LandscapingDetails)
class LandscapingDetailsAdmin(admin.ModelAdmin):
    list_display = (
        'overview',
        'landscape_area_sqm',
        'landscape_type',
    )
