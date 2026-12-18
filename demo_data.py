import os
from datetime import date

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from apps.assets.models import Asset, Assignment, Category, Employee, Repair, Service

staff = []
for i, dept in enumerate(["Exam", "Certificate", "Computer Cell", "Accounts", "Registration"], 1):
    person, _ = Employee.objects.get_or_create(
        employee_id=f"DEMO-{i:03}",
        defaults={"name": f"Demo Employee {i}", "email": f"demo{i}@example.com",
                  "department": dept, "designation": "Officer"})
    staff.append(person)

number = 0
items = []
for category, device, count in [("Laptop", "Dell Laptop", 5), ("Desktop", "HP Desktop", 4),
                                ("Monitor", "Samsung Monitor", 3), ("Printer", "Canon Printer", 2)]:
    cat, _ = Category.objects.get_or_create(name=category)
    for _i in range(count):
        number += 1
        item, new = Asset.objects.get_or_create(
            tag=f"DEMO-{number:03}", defaults={"name": device, "category": cat})
        items.append(item)
        if new and number % 3 == 0:
            Assignment.objects.create(asset=item, employee=staff[number % len(staff)])

Service.objects.get_or_create(
    asset=items[0], service_date=date(2026, 12, 1),
    defaults={"provider": "IT Cell", "details": "Cleaning and update", "cost": 500})
Repair.objects.get_or_create(asset=items[1], problem="Keyboard not working")

print("Sample data added.")
