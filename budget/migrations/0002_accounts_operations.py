import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('budget', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='Account',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=40)),
                ('bank', models.CharField(choices=[('Сбер', 'Сбер'), ('Т-Банк', 'Т-Банк'), ('ВТБ', 'ВТБ'), ('Альфа-Банк', 'Альфа-Банк'), ('Наличные', 'Наличные'), ('Другой', 'Другой')], max_length=20)),
                ('initial_balance', models.DecimalField(decimal_places=2, max_digits=12)),
                ('archived', models.BooleanField(default=False)),
                ('wallet', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='accounts', to='budget.wallet')),
            ],
            options={
                'ordering': ['id'],
            },
        ),
        migrations.CreateModel(
            name='Operation',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('kind', models.CharField(choices=[('expense', 'Трата'), ('income', 'Пополнение')], max_length=7)),
                ('amount', models.DecimalField(decimal_places=2, max_digits=12)),
                ('place', models.CharField(blank=True, max_length=60)),
                ('date', models.DateField(default=django.utils.timezone.localdate)),
                ('account', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='operations', to='budget.account')),
                ('category', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to='budget.category')),
            ],
            options={
                'ordering': ['-date', '-id'],
            },
        ),
    ]
