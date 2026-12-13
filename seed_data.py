#!/usr/bin/env python
"""
Seed script to populate MongoDB with sample data.
Run this once if your MongoDB is empty.

Usage: python seed_data.py
"""

import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'MaintaTex.settings')
django.setup()

from mongoengine import disconnect, connect
from datetime import datetime, timezone

from core.models import Profile, Machine, Breakdown, Intervention
from django.contrib.auth.models import User

# Connect to MongoDB
disconnect()
connect(db='maintatex', host='mongodb://localhost:27017/maintatex')

print("Seeding MongoDB...")

# Create users
users = [
    ('admin', 'admin@maintatex.com', 'Admin', 'User', True, True),
    ('prod_mgr', 'prod@maintatex.com', 'Production', 'Manager', False, False),
    ('maint_mgr', 'maint@maintatex.com', 'Maintenance', 'Manager', False, False),
    ('tech1', 'tech1@maintatex.com', 'Technician', 'One', False, False),
    ('tech2', 'tech2@maintatex.com', 'Technician', 'Two', False, False),
]

for username, email, first, last, is_staff, is_super in users:
    user, _ = User.objects.get_or_create(username=username, defaults={
        'email': email, 'first_name': first, 'last_name': last,
        'is_staff': is_staff, 'is_superuser': is_super
    })
    if _:
        user.set_password('admin123')
        user.save()
        print(f"Created user: {username}")

# Create profiles
profiles = [
    ('admin', 'administrator', '+21612345678'),
    ('prod_mgr', 'production_manager', '+21612345679'),
    ('maint_mgr', 'maintenance_manager', '+21612345680'),
    ('tech1', 'technician', '+21612345681'),
    ('tech2', 'technician', '+21612345682'),
]

for uid, role, phone in profiles:
    Profile.objects.get_or_create(user_id=uid, defaults={'role': role, 'phone_number': phone})
print("Created 5 profiles")

# Create machines
m1 = Machine.objects.get_or_create(code='CNC-001', defaults={'name': 'CNC Mill A', 'machine_type': 'CNC Mill', 'location': 'Building A', 'status': 'operational'})[0]
m2 = Machine.objects.get_or_create(code='LAT-002', defaults={'name': 'Lathe B', 'machine_type': 'Lathe', 'location': 'Building A', 'status': 'broken'})[0]
m3 = Machine.objects.get_or_create(code='PR-003', defaults={'name': 'Press C', 'machine_type': 'Hydraulic Press', 'location': 'Building B', 'status': 'operational'})[0]
print("Created 3 machines")

# Create breakdowns
bd1 = Breakdown.objects.get_or_create(machine=m1, description='Spindle motor not starting', defaults={
    'category': 'electrical', 'priority': 'high', 'status': 'in_progress', 'reported_by_user_id': 'prod_mgr', 'breakdown_date': datetime.now(timezone.utc)
})[0]
bd2 = Breakdown.objects.get_or_create(machine=m2, description='Vibration during operation', defaults={
    'category': 'mechanical', 'priority': 'medium', 'status': 'reported', 'reported_by_user_id': 'prod_mgr', 'breakdown_date': datetime.now(timezone.utc)
})[0]
print("Created 2 breakdowns")

# Create interventions
int1 = Intervention.objects.get_or_create(breakdown=bd1, defaults={
    'technician_user_id': 'tech1', 'diagnosis': 'Replacing faulty spindle bearing', 'repair_description': 'Spindle bearing replaced', 'status': 'completed', 'intervention_date': datetime.now(timezone.utc)
})[0]
int2 = Intervention.objects.get_or_create(breakdown=bd2, defaults={
    'technician_user_id': 'tech2', 'diagnosis': 'Checking vibration source', 'repair_description': 'Balance corrected', 'status': 'in_progress', 'intervention_date': datetime.now(timezone.utc)
})[0]
print("Created 2 interventions")

print("\nDone! Login with: admin / admin123")
