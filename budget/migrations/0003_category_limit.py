from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('budget', '0002_accounts_operations'),
    ]

    operations = [
        migrations.AddField(
            model_name='category',
            name='limit',
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True),
        ),
    ]
