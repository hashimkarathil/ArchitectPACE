
from django.db import models
from projects.models import Project


class ProjectOverview(models.Model):

    PROJECT_TYPE_CHOICES = [
        ('building', 'Residential Building'),
        ('apartment', 'Apartment'),
        ('road', 'Road'),
        ('bridge', 'Bridge'),
        ('commercial', 'Commercial'),
        ('industrial', 'Industrial'),
        ('renovation', 'Renovation'),
        ('landscaping', 'Landscaping'),
        ('other', 'Other'),
    ]

    project = models.OneToOneField(
        Project,
        on_delete=models.CASCADE,
        related_name='structure_overview'
    )

    project_type = models.CharField(
        max_length=30,
        choices=PROJECT_TYPE_CHOICES,
        default='building'
    )

    overview_description = models.TextField(blank=True)
    project_scope = models.TextField(blank=True)

    site_area_sqm = models.DecimalField(
        max_digits=12, decimal_places=2,
        null=True, blank=True
    )

    structural_system = models.CharField(
        max_length=200, blank=True
    )

    foundation_type = models.CharField(
        max_length=200, blank=True
    )

    construction_method = models.CharField(
        max_length=200, blank=True
    )

    client_visible = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.project.name} - Structure Overview"


class BuildingDetails(models.Model):

    overview = models.OneToOneField(
        ProjectOverview,
        on_delete=models.CASCADE,
        related_name='building_details'
    )

    building_usage = models.CharField(
        max_length=150, blank=True
    )

    plot_area_sqm = models.DecimalField(
        max_digits=12, decimal_places=2,
        null=True, blank=True
    )

    built_up_area_sqm = models.DecimalField(
        max_digits=12, decimal_places=2,
        null=True, blank=True
    )

    number_of_floors = models.PositiveIntegerField(
        null=True, blank=True
    )

    building_height_m = models.DecimalField(
        max_digits=8, decimal_places=2,
        null=True, blank=True
    )

    total_units = models.PositiveIntegerField(
        null=True, blank=True
    )

    bedrooms = models.PositiveIntegerField(
        null=True, blank=True
    )

    bathrooms = models.PositiveIntegerField(
        null=True, blank=True
    )

    parking_spaces = models.PositiveIntegerField(
        null=True, blank=True
    )

    unit_types = models.TextField(blank=True)

    amenities = models.TextField(blank=True)

    def __str__(self):
        return f"Building Details - {self.overview.project.name}"


class RoadDetails(models.Model):

    overview = models.OneToOneField(
        ProjectOverview,
        on_delete=models.CASCADE,
        related_name='road_details'
    )

    road_category = models.CharField(
        max_length=150, blank=True
    )

    road_length_km = models.DecimalField(
        max_digits=10, decimal_places=3,
        null=True, blank=True
    )

    road_width_m = models.DecimalField(
        max_digits=8, decimal_places=2,
        null=True, blank=True
    )

    total_road_area_sqm = models.DecimalField(
        max_digits=12, decimal_places=2,
        null=True, blank=True
    )

    pavement_type = models.CharField(
        max_length=150, blank=True
    )

    pavement_material = models.CharField(
        max_length=150, blank=True
    )

    shoulder_width_m = models.DecimalField(
        max_digits=8, decimal_places=2,
        null=True, blank=True
    )

    drainage_details = models.TextField(blank=True)
    culvert_details = models.TextField(blank=True)

    def __str__(self):
        return f"Road Details - {self.overview.project.name}"


class BridgeDetails(models.Model):

    overview = models.OneToOneField(
        ProjectOverview,
        on_delete=models.CASCADE,
        related_name='bridge_details'
    )

    bridge_type = models.CharField(
        max_length=150, blank=True
    )

    bridge_length_m = models.DecimalField(
        max_digits=10, decimal_places=2,
        null=True, blank=True
    )

    bridge_width_m = models.DecimalField(
        max_digits=8, decimal_places=2,
        null=True, blank=True
    )

    number_of_spans = models.PositiveIntegerField(
        null=True, blank=True
    )

    number_of_piers = models.PositiveIntegerField(
        null=True, blank=True
    )

    deck_type = models.CharField(
        max_length=150, blank=True
    )

    foundation_type = models.CharField(
        max_length=200, blank=True
    )

    design_load_tonnes = models.DecimalField(
        max_digits=10, decimal_places=2,
        null=True, blank=True
    )

    additional_details = models.TextField(blank=True)

    def __str__(self):
        return f"Bridge Details - {self.overview.project.name}"


class RenovationDetails(models.Model):

    overview = models.OneToOneField(
        ProjectOverview,
        on_delete=models.CASCADE,
        related_name='renovation_details'
    )

    existing_area_sqm = models.DecimalField(
        max_digits=12, decimal_places=2,
        null=True, blank=True
    )

    renovation_area_sqm = models.DecimalField(
        max_digits=12, decimal_places=2,
        null=True, blank=True
    )

    renovation_type = models.CharField(
        max_length=200, blank=True
    )

    scope_of_work = models.TextField(blank=True)

    def __str__(self):
        return f"Renovation Details - {self.overview.project.name}"


class LandscapingDetails(models.Model):

    overview = models.OneToOneField(
        ProjectOverview,
        on_delete=models.CASCADE,
        related_name='landscaping_details'
    )

    landscape_area_sqm = models.DecimalField(
        max_digits=12, decimal_places=2,
        null=True, blank=True
    )

    landscape_type = models.CharField(
        max_length=150, blank=True
    )

    pathway_details = models.TextField(blank=True)
    planting_details = models.TextField(blank=True)
    irrigation_details = models.TextField(blank=True)

    def __str__(self):
        return f"Landscaping Details - {self.overview.project.name}"
