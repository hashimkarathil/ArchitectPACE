from django.db import models, transaction
from projects.models import Project
from django.core.exceptions import ValidationError

class Resource(models.Model):

    RESOURCE_TYPE_CHOICES = [
        ('material', 'Material'),
        ('equipment', 'Equipment'),
        ('tool', 'Tool'),
        ('other', 'Other'),
    ]

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='resources'
    )

    name = models.CharField(
        max_length=200
    )

    resource_type = models.CharField(
        max_length=20,
        choices=RESOURCE_TYPE_CHOICES,
        default='material'
    )

    description = models.TextField(
        blank=True
    )

    unit = models.CharField(
        max_length=50
    )

    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )


    opening_quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    minimum_stock = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    unit_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    supplier = models.CharField(
        max_length=200,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    @property
    def total_value(self):
        return self.quantity * self.unit_cost

    @property
    def is_low_stock(self):
        return self.quantity <= self.minimum_stock

    def save(self, *args, **kwargs):

        # Set opening stock only when creating a new resource.
        if self.pk is None:
            self.opening_quantity = self.quantity

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} - {self.project.name}"



def recalculate_resource_stock(resource_id):
    """
    Recalculate current stock from opening quantity
    and all transactions that affect stock.
    """

    resource = Resource.objects.select_for_update().get(
        id=resource_id
    )

    stock = resource.opening_quantity

    transactions = ResourceTransaction.objects.filter(
        resource=resource,
        affects_stock=True
    ).order_by(
        'transaction_date',
        'created_at',
        'id'
    )

    for item in transactions:

        if item.transaction_type == 'received':
            stock += item.quantity

        elif item.transaction_type == 'issued':

            if item.quantity > stock:
                raise ValidationError(
                    f'Insufficient stock for {resource.name}. '
                    f'Available: {stock} {resource.unit}.'
                )

            stock -= item.quantity

        elif item.transaction_type == 'adjustment':
            stock = item.quantity

    resource.quantity = stock

    resource.save(
        update_fields=['quantity', 'updated_at']
    )


class ResourceTransaction(models.Model):

    TRANSACTION_TYPE_CHOICES = [
        ('received', 'Received'),
        ('issued', 'Issued'),
        ('adjustment', 'Adjustment'),
    ]

    resource = models.ForeignKey(
        Resource,
        on_delete=models.CASCADE,
        related_name='transactions'
    )

    transaction_type = models.CharField(
        max_length=20,
        choices=TRANSACTION_TYPE_CHOICES
    )

    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    affects_stock = models.BooleanField(
        default=False
    )

    transaction_date = models.DateField()

    remarks = models.TextField(
        blank=True
    )

    created_by = models.ForeignKey(
        'identity.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='resource_transactions'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return (
            f"{self.resource.name} - "
            f"{self.transaction_type} - {self.quantity}"
        )

    def save(self, *args, **kwargs):

        with transaction.atomic():

            resource = Resource.objects.select_for_update().get(
                id=self.resource_id
            )

            is_new = self.pk is None

            if not is_new:

                old_transaction = ResourceTransaction.objects.get(
                    pk=self.pk
                )

                if not old_transaction.affects_stock:
                    raise ValidationError(
                        'Historical transactions cannot be edited.'
                    )

                if old_transaction.resource_id != self.resource_id:
                    raise ValidationError(
                        'A transaction cannot be moved to another resource.'
                    )

            # Every newly created transaction affects stock.
            self.affects_stock = True

            super().save(*args, **kwargs)

            recalculate_resource_stock(resource.id)

    def delete(self, *args, **kwargs):

        with transaction.atomic():

            resource = Resource.objects.select_for_update().get(
                id=self.resource_id
            )

            if not self.affects_stock:
                raise ValidationError(
                    'Historical transactions cannot be deleted.'
                )

            result = super().delete(*args, **kwargs)

            recalculate_resource_stock(resource.id)

            return result
