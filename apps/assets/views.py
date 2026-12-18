from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, ProtectedError, Sum
from django.forms import DateInput, modelform_factory
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from .models import Asset, Assignment, Category, Employee, Service, Repair

# slug: (model, title, form fields, table columns)
PAGES = {
    "employees": (Employee, "Employees",
        ["employee_id", "name", "email", "department", "designation", "room_no"],
        ["employee_id", "name", "department", "designation", "room_no"]),
    "devices": (Asset, "Devices",
        ["tag", "name", "category", "serial_no", "purchase_date", "warranty_end"],
        ["tag", "name", "category", "status", "warranty_end"]),
    "categories": (Category, "Categories", ["name"], ["name"]),
    "repairs": (Repair, "Repairs",
        ["asset", "problem", "fixed"],
        ["asset", "problem", "reported_on", "fixed"]),
    "services": (Service, "Services",
        ["asset", "service_date", "provider", "details", "cost"],
        ["asset", "service_date", "provider", "cost"]),
}


def make_form(model, fields, data=None, instance=None):
    widgets = {f: DateInput(attrs={"type": "date"}, format="%Y-%m-%d")
               for f in ("purchase_date", "warranty_end", "service_date") if f in fields}
    return modelform_factory(model, fields=fields, widgets=widgets)(data, instance=instance)


def chart_data():
    status = dict(Asset.STATUS)
    by_status = Asset.objects.values("status").annotate(n=Count("id"))
    cats = Category.objects.annotate(n=Count("asset"))
    return {
        "status": {"labels": [status[r["status"]] for r in by_status],
                   "values": [r["n"] for r in by_status]},
        "category": {"labels": [c.name for c in cats], "values": [c.n for c in cats]},
    }


def summary():
    return {
        "total": Asset.objects.count(),
        "available": Asset.objects.filter(status="available").count(),
        "assigned": Asset.objects.filter(status="assigned").count(),
        "staff": Employee.objects.count(),
        "charts": chart_data(),
        "active": Assignment.objects.filter(returned_at=None).order_by("-assigned_at"),
    }


@login_required
def dashboard(request):
    return render(request, "dashboard.html", summary())


@login_required
def reports(request):
    context = summary()
    context["cost"] = Service.objects.aggregate(s=Sum("cost"))["s"] or 0
    return render(request, "reports.html", context)


def cell(obj, field):
    show = getattr(obj, f"get_{field}_display", None)
    value = show() if show else getattr(obj, field)
    return "-" if value in (None, "") else value


@login_required
def listing(request, slug):
    model, title, _, columns = PAGES[slug]
    rows = [(o.pk, [cell(o, c) for c in columns]) for o in model.objects.order_by("-pk")]
    heads = [c.replace("_", " ").capitalize() for c in columns]
    return render(request, "list.html",
                  {"title": title, "slug": slug, "heads": heads, "rows": rows})


@login_required
def edit(request, slug, pk=None):
    model, title, fields, _ = PAGES[slug]
    obj = get_object_or_404(model, pk=pk) if pk else None
    form = make_form(model, fields, request.POST or None, obj)
    if form.is_valid():
        form.save()
        messages.success(request, "Saved.")
        return redirect("list", slug)
    return render(request, "form.html", {"title": title, "form": form})


@login_required
@require_POST
def delete(request, slug, pk):
    try:
        get_object_or_404(PAGES[slug][0], pk=pk).delete()
        messages.success(request, "Deleted.")
    except ProtectedError:
        messages.error(request, "Cannot delete: other records use this item.")
    return redirect("list", slug)


@login_required
def assignments(request):
    form = make_form(Assignment, ["asset", "employee"], request.POST or None)
    form.fields["asset"].queryset = Asset.objects.filter(status="available")
    if form.is_valid():
        form.save()
        messages.success(request, "Device assigned.")
        return redirect("assignments")
    return render(request, "assignments.html",
                  {"form": form, "records": Assignment.objects.order_by("-assigned_at")})


@login_required
@require_POST
def give_back(request, pk):
    record = get_object_or_404(Assignment, pk=pk, returned_at=None)
    record.returned_at = timezone.now()
    record.save()
    messages.success(request, "Device returned.")
    return redirect("assignments")
