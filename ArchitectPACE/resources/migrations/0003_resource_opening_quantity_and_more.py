
from django.db import migrations, models


def preserve_existing_stock(apps, schema_editor):
    Resource = apps.get_model('resources', 'Resource')

    for resource in Resource.objects.all().iterator():
        resource.opening_quantity = resource.quantity
        resource.save(update_fields=['opening_quantity'])


class Migration(migrations.Migration):

    dependencies = [
        ('resources', '0002_resourcetransaction'),
    ]

    operations = [
        migrations.AddField(
            model_name='resource',
            name='opening_quantity',
            field=models.DecimalField(
                decimal_places=2,
                default=0,
                max_digits=12
            ),
        ),

        migrations.AddField(
            model_name='resourcetransaction',
            name='affects_stock',
            field=models.BooleanField(default=False),
        ),

        migrations.RunPython(
            preserve_existing_stock,
            migrations.RunPython.noop
        ),
    ]
