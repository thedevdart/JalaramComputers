from django.db import migrations

OLD_EMAIL = 'jalaramcomputers21@gmail.com'
NEW_EMAIL = 'support@jalaramcomputers.com'


def update_email(apps, schema_editor):
    SiteSettings = apps.get_model('shop', 'SiteSettings')
    SiteSettings.objects.filter(email=OLD_EMAIL).update(email=NEW_EMAIL)


def revert_email(apps, schema_editor):
    SiteSettings = apps.get_model('shop', 'SiteSettings')
    SiteSettings.objects.filter(email=NEW_EMAIL).update(email=OLD_EMAIL)


class Migration(migrations.Migration):

    dependencies = [
        ('shop', '0008_promocode_alter_productpromo_options'),
    ]

    operations = [
        migrations.RunPython(update_email, revert_email),
    ]
