from django.db import models
from clients.models import Client


class Project(models.Model):

    STATUS_CHOICES = [
        ('planning', 'Planning'),
        ('ongoing', 'Ongoing'),
        ('on_hold', 'On Hold'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    name = models.CharField(max_length=200)
    project_code = models.CharField(max_length=50, unique=True)

    client = models.ForeignKey(
        Client,
        on_delete=models.CASCADE,
        related_name='projects',
        null=True
    )

    description = models.TextField(blank=True)
    location = models.CharField(max_length=300, blank=True)
    start_date = models.DateField(null=True, blank=True)
    expected_end_date = models.DateField(null=True, blank=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='planning'
    )

    progress = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def update_progress(self):
        stages = self.stages.all()

        if not stages.exists():
            self.progress = 0
            self.status = 'planning'

        else:
            total_progress = sum(
                stage.progress for stage in stages
            )

            self.progress = round(
                total_progress / stages.count()
            )

            if self.progress >= 100:
                self.progress = 100
                self.status = 'completed'

            elif self.progress > 0:
                self.status = 'ongoing'

            else:
                self.status = 'planning'

        self.save(
            update_fields=[
                'progress',
                'status',
                'updated_at'
            ]
    )

    def __str__(self):
        return f"{self.project_code} - {self.name}"