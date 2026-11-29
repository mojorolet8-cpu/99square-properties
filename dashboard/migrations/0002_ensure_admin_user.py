from django.db import migrations
from django.contrib.auth.hashers import make_password

def ensure_admin_credentials(apps, schema_editor):
    User = apps.get_model('auth', 'User')
    
    # 1. Primary admin superuser
    admin_user, _ = User.objects.get_or_create(username='admin')
    admin_user.email = 'admin@99squareproperties.com'
    admin_user.first_name = 'Super'
    admin_user.last_name = 'Admin'
    admin_user.is_staff = True
    admin_user.is_superuser = True
    admin_user.is_active = True
    admin_user.password = make_password('admin123')
    admin_user.save()

    # 2. Secondary nischay superuser
    nischay_user, _ = User.objects.get_or_create(username='nischay')
    nischay_user.email = 'nischaymk9225@gmail.com'
    nischay_user.first_name = 'Nischay'
    nischay_user.last_name = 'Admin'
    nischay_user.is_staff = True
    nischay_user.is_superuser = True
    nischay_user.is_active = True
    nischay_user.password = make_password('admin123')
    nischay_user.save()

def reverse_noop(apps, schema_editor):
    pass

class Migration(migrations.Migration):

    dependencies = [
        ('dashboard', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(ensure_admin_credentials, reverse_noop),
    ]
