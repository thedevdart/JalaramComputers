from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('shop', '0007_order_stock_adjusted'),
    ]

    operations = [
        migrations.CreateModel(
            name='PromoCode',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('code', models.CharField(max_length=50, unique=True)),
                ('discount', models.PositiveIntegerField(
                    help_text='Percentage discount applied at checkout (0–100).',
                )),
                ('description', models.CharField(
                    blank=True, default='', max_length=200,
                    help_text='Internal note — not shown to customers.',
                )),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'ordering': ['code'],
            },
        ),
        migrations.AlterModelOptions(
            name='productpromo',
            options={
                'verbose_name': 'product with promo',
                'verbose_name_plural': 'products with promos',
            },
        ),
    ]
