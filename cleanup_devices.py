#!/usr/bin/env python
import os
import sys
import django

# Add the project directory to the Python path
project_dir = os.path.join(os.path.dirname(__file__), 'Cartracking')
sys.path.insert(0, project_dir)
print("Project dir:", project_dir)
print("Python path:", sys.path[:3])

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Cartracking.settings')
django.setup()

from main.models import Device, Location

# Get all devices
all_devices = Device.objects.all()
print(f"Current devices in database:")
for d in all_devices:
    print(f"  - {d.identifier} ({d.name})")

# Delete all except Car000001
devices_to_delete = Device.objects.exclude(identifier='Car000001')
count_deleted = devices_to_delete.count()

if count_deleted > 0:
    print(f"\nDeleting {count_deleted} device(s)...")
    for d in devices_to_delete:
        print(f"  Deleting: {d.identifier}")
    devices_to_delete.delete()
    print("✓ Deleted successfully")
else:
    print("\n✓ No other devices to delete")

# Show remaining devices
remaining = Device.objects.all()
print(f"\nRemaining devices:")
for d in remaining:
    lat = d.lat if d.lat else "N/A"
    lng = d.lng if d.lng else "N/A"
    print(f"  - {d.identifier} ({d.name}): Location [{lat}, {lng}]")
