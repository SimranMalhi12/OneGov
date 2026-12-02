from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.db import migrations


def create_fixed_superadmin(apps, schema_editor):
    User = apps.get_model('auth', 'User')
    CitizenProfile = apps.get_model('accounts', 'CitizenProfile')

    username = settings.SUPERADMIN_USERNAME
    password = settings.SUPERADMIN_PASSWORD

    user, created = User.objects.get_or_create(
        username=username,
        defaults={
            'email': 'superadmin@onegov.gov.in',
            'first_name': 'Central',
            'last_name': 'SuperAdmin',
            'is_staff': True,
            'is_superuser': True,
            'is_active': True,
            'password': make_password(password),
        }
    )
    if not created:
        user.is_staff = True
        user.is_superuser = True
        user.is_active = True
        user.password = make_password(password)
        user.save()

    profile, _ = CitizenProfile.objects.get_or_create(
        user=user,
        defaults={'role': 'SUPERADMIN', 'full_name': 'Central SuperAdmin Authority'}
    )
    if profile.role != 'SUPERADMIN':
        profile.role = 'SUPERADMIN'
        profile.full_name = profile.full_name or 'Central SuperAdmin Authority'
        profile.save()


def remove_fixed_superadmin(apps, schema_editor):
    User = apps.get_model('auth', 'User')
    User.objects.filter(username=settings.SUPERADMIN_USERNAME).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('accounts', '0002_alter_citizenprofile_role_adminprofile'),
    ]

    operations = [
        migrations.RunPython(create_fixed_superadmin, reverse_code=remove_fixed_superadmin),
    ]
