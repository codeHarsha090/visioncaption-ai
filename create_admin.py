#!/usr/bin/env python
"""
Quick script to create or update the admin user for VisionCaption AI.
Set ADMIN_USERNAME, ADMIN_EMAIL, and ADMIN_PASSWORD env vars in production.
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from apps.accounts.models import User

username = os.environ.get('ADMIN_USERNAME', 'admin')
email = os.environ.get('ADMIN_EMAIL', 'admin@visioncaption.ai')
password = os.environ.get('ADMIN_PASSWORD')

if not password:
    raise SystemExit("Set the ADMIN_PASSWORD environment variable before running create_admin.py")

user, created = User.objects.get_or_create(
    username=username,
    defaults={'email': email, 'is_staff': True, 'is_superuser': True},
)
user.email = email
user.is_staff = True
user.is_superuser = True
user.set_password(password)
user.save()

action = "created" if created else "updated"
print(f"Admin user '{username}' {action}.")
