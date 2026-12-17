from django.contrib import admin
from django.db.models import Count
from django.shortcuts import render
from .models import Employee, Category, Asset, Assignment, Repair, Report

admin.site.register([Employee, Category, Asset, Repair])


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def changelist_view(self, request, extra_context=None):
        return render(request, "report.html", {
            "total": Asset.objects.count(),
            "by_category": Category.objects.annotate(n=Count("asset")),
            "assigned": Assignment.objects.filter(returned_at=None),
            "repairs": Repair.objects.filter(fixed=False),
        })




@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = ["asset", "employee", "assigned_at", "returned_at"]

    def get_readonly_fields(self, request, obj=None):
        if obj is None:
            return ["returned_at"]
        if obj.returned_at:
            return ["asset", "employee", "returned_at"]
        return ["asset", "employee"]

    def has_delete_permission(self, request, obj=None):
        return False

    

from .models import Service


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ["asset", "service_date", "provider", "cost"]
    
    