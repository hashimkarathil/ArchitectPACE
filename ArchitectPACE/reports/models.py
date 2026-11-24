from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError

from projects.models import Project
from stages.models import ProjectStage


class DailySiteReport(models.Model):

    WEATHER_CHOICES = [
        ('sunny', 'Sunny'),
        ('cloudy', 'Cloudy'),
        ('rainy', 'Rainy'),
        ('stormy', 'Stormy'),
        ('other', 'Other'),
    ]

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='daily_reports'
    )

    stage = models.ForeignKey(
        ProjectStage,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='daily_reports'
    )

    report_date = models.DateField()

    work_completed = models.TextField()

    progress = models.PositiveIntegerField(
        default=0,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(100),
        ]
    )

    workers_count = models.PositiveIntegerField(
        default=0
    )

    weather = models.CharField(
        max_length=20,
        choices=WEATHER_CHOICES,
        default='sunny'
    )

    site_conditions = models.TextField(
        blank=True
    )

    issues = models.TextField(
        blank=True
    )

    remarks = models.TextField(
        blank=True
    )

    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='daily_site_reports'
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )


    def clean(self):

        super().clean()

        if self.progress is not None and self.progress > 100:
            raise ValidationError({
                'progress': 'Progress must be between 0 and 100.'
            })

        if self.workers_count is not None and self.workers_count < 0:
            raise ValidationError({
                'workers_count': 'Worker count cannot be negative.'
            })

        if self.stage and self.project_id:
            if self.stage.project_id != self.project_id:
                raise ValidationError({
                    'stage': 'The selected stage must belong to this project.'
                })

        if not self.work_completed or not self.work_completed.strip():
            raise ValidationError({
                'work_completed': 'Please describe the work completed.'
            })

    class Meta:
        ordering = ['-report_date', '-created_at']

    def __str__(self):
        return f"{self.project.name} - {self.report_date}"