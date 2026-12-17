from django.core.exceptions import ValidationError
from django.db import models


class Employee(models.Model):
    employee_id = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    department = models.CharField(max_length=50)
    designation = models.CharField(max_length=50, blank=True)
    room_no = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return f"{self.employee_id} - {self.name}"


class Category(models.Model):
    name = models.CharField(max_length=50, unique=True)

    class Meta:
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name


class Asset(models.Model):
    STATUS = [("available", "Available"), ("assigned", "Assigned"),
              ("maintenance", "Maintenance")]
    tag = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=100)
    category = models.ForeignKey(Category, on_delete=models.PROTECT)
    status = models.CharField(max_length=20, choices=STATUS, default="available")
    serial_no = models.CharField(max_length=50, blank=True)
    purchase_date = models.DateField(null=True, blank=True)
    warranty_end = models.DateField(null=True, blank=True)

    def __str__(self):
        return f"{self.tag} - {self.name}"


class Assignment(models.Model):
    asset = models.ForeignKey(Asset, on_delete=models.PROTECT)
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT)
    assigned_at = models.DateTimeField(auto_now_add=True)
    returned_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.asset} - {self.employee}"

    def clean(self):
        if self._state.adding and self.asset_id and self.asset.status != "available":
            raise ValidationError({"asset": "This asset is not available."})

    def save(self, *args, **kwargs):
        adding = self._state.adding
        super().save(*args, **kwargs)
        if adding:
            self.asset.status = "assigned"
            self.asset.save()
        elif self.returned_at:
            self.asset.status = "available"
            self.asset.save()


class Repair(models.Model):
    asset = models.ForeignKey(Asset, on_delete=models.PROTECT)
    problem = models.TextField()
    reported_on = models.DateField(auto_now_add=True)
    fixed = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.asset} - {self.problem[:30]}"


class Report(Asset):
    class Meta:
        proxy = True
        verbose_name_plural = "Reports"

        

class Service(models.Model):
    asset = models.ForeignKey(Asset, on_delete=models.PROTECT)
    service_date = models.DateField()
    provider = models.CharField(max_length=100)
    details = models.TextField()
    cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    def __str__(self):
        return f"{self.asset} - {self.service_date}"