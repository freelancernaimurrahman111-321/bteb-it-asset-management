"""Run beside manage.py:  python upgrade.py        (new pages)
                          python upgrade.py demo   (new pages + sample data)"""
import os
import shutil
import sys
from pathlib import Path

FILES = {}

FILES["apps/assets/views.py"] = r'''
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, ProtectedError, Sum
from django.forms import DateInput, modelform_factory
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from .models import Asset, Assignment, Category, Employee, Service

# slug: (model, title, form fields, table columns)
PAGES = {
    "employees": (Employee, "Employees",
        ["employee_id", "name", "email", "department", "designation", "room_no"],
        ["employee_id", "name", "department", "designation", "room_no"]),
    "devices": (Asset, "Devices",
        ["tag", "name", "category", "serial_no", "purchase_date", "warranty_end"],
        ["tag", "name", "category", "status", "warranty_end"]),
    "categories": (Category, "Categories", ["name"], ["name"]),
    "services": (Service, "Maintenance Logs",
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
'''

FILES["config/urls.py"] = r'''
from django.contrib import admin
from django.contrib.auth import views as auth
from django.urls import path, register_converter
from apps.assets import views


class Page:
    regex = "employees|devices|categories|services"

    def to_python(self, value):
        return value

    def to_url(self, value):
        return value


register_converter(Page, "page")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("login/", auth.LoginView.as_view(template_name="login.html"), name="login"),
    path("logout/", auth.LogoutView.as_view(), name="logout"),
    path("", views.dashboard, name="dashboard"),
    path("reports/", views.reports, name="reports"),
    path("assignments/", views.assignments, name="assignments"),
    path("assignments/<int:pk>/return/", views.give_back, name="give_back"),
    path("<page:slug>/", views.listing, name="list"),
    path("<page:slug>/add/", views.edit, name="add"),
    path("<page:slug>/<int:pk>/", views.edit, name="edit"),
    path("<page:slug>/<int:pk>/delete/", views.delete, name="delete"),
]
'''

FILES["templates/base.html"] = r'''<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>BTEB ITAMS</title>
<style>
  body { margin:0; display:flex; min-height:100vh; font-family:Segoe UI,Arial,sans-serif; background:#eef2f9; color:#111827; }
  nav { width:220px; background:#080d1a; padding:20px 12px; flex-shrink:0; }
  nav h2 { color:#fff; font-size:18px; margin:0 8px 20px; }
  nav a { display:block; color:#cbd5e1; text-decoration:none; padding:11px 12px; border-radius:8px; }
  nav a:hover, nav a:focus { background:#1e3a8a; color:#fff; }
  main { flex:1; padding:25px; min-width:0; }
  .box { background:#fff; border-radius:12px; padding:20px; margin-bottom:20px; overflow-x:auto; }
  .grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:15px; }
  .charts { grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); }
  .big { display:block; font-size:32px; color:#3b5bdb; }
  table { width:100%; border-collapse:collapse; }
  th,td { text-align:left; padding:11px; border-bottom:1px solid #e5e7eb; }
  .btn, button { background:#3b5bdb; color:#fff; border:0; border-radius:7px; padding:9px 14px; text-decoration:none; cursor:pointer; }
  .red { background:#dc2626; }
  input, select, textarea { display:block; width:100%; max-width:420px; padding:9px; margin-top:5px; box-sizing:border-box; }
  @media (max-width:700px) { body { display:block; } nav { width:auto; } }
  @media print { nav, button, .btn { display:none; } }
</style>
<nav>
  <h2>BTEB ITAMS</h2>
  <a href="{% url 'dashboard' %}">Dashboard</a>
  <a href="{% url 'list' 'devices' %}">Devices</a>
  <a href="{% url 'assignments' %}">Assignments</a>
  <a href="{% url 'list' 'services' %}">Maintenance Logs</a>
  <a href="{% url 'list' 'employees' %}">Employees</a>
  <a href="{% url 'list' 'categories' %}">Categories</a>
  <a href="{% url 'reports' %}">Reports</a>
  <form method="post" action="{% url 'logout' %}">{% csrf_token %}<button>Logout</button></form>
</nav>
<main>
  {% for m in messages %}<div class="box">{{ m }}</div>{% endfor %}
  {% block content %}{% endblock %}
</main>
'''

FILES["templates/charts.html"] = r'''<div class="grid charts">
  <div class="box"><h3>Device status</h3><canvas id="status"></canvas></div>
  <div class="box"><h3>Devices by category</h3><canvas id="category"></canvas></div>
</div>
{{ charts|json_script:"chart-data" }}
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
<script>
  const data = JSON.parse(document.getElementById("chart-data").textContent);
  const colors = {Assigned:"#2563eb", Available:"#10b981", Maintenance:"#f59e0b"};
  new Chart(document.getElementById("status"), {type:"doughnut", data:{labels:data.status.labels,
    datasets:[{data:data.status.values, backgroundColor:data.status.labels.map(l => colors[l])}]}});
  new Chart(document.getElementById("category"), {type:"bar", data:{labels:data.category.labels,
    datasets:[{label:"Devices", data:data.category.values, backgroundColor:"#6366f1"}]},
    options:{scales:{y:{beginAtZero:true, ticks:{precision:0}}}}});
</script>
'''

CARDS = r'''<div class="grid">
  <div class="box">Total devices<span class="big">{{ total }}</span></div>
  <div class="box">Available<span class="big">{{ available }}</span></div>
  <div class="box">Assigned<span class="big">{{ assigned }}</span></div>
  <div class="box">Employees<span class="big">{{ staff }}</span></div>
</div>
{% include "charts.html" %}
<div class="box"><h3>Devices in use</h3><table>
  <tr><th>Device</th><th>Employee</th><th>Date</th></tr>
  {% for a in active %}<tr><td>{{ a.asset }}</td><td>{{ a.employee }}</td><td>{{ a.assigned_at|date:"d M Y" }}</td></tr>
  {% empty %}<tr><td colspan="3">No device is assigned.</td></tr>{% endfor %}
</table></div>
'''

FILES["templates/dashboard.html"] = (
    '{% extends "base.html" %}{% block content %}<h1>Dashboard</h1>\n'
    + CARDS + "{% endblock %}")

FILES["templates/reports.html"] = (
    '{% extends "base.html" %}{% block content %}<h1>Reports</h1>\n'
    '<p>Total service cost: {{ cost }} Tk</p>\n'
    '<button onclick="window.print()">Print report</button>\n'
    + CARDS + "{% endblock %}")

FILES["templates/list.html"] = r'''{% extends "base.html" %}{% block content %}
<h1>{{ title }}</h1>
<p><a class="btn" href="{% url 'add' slug %}">Add new</a></p>
<div class="box"><table>
  <tr>{% for h in heads %}<th>{{ h }}</th>{% endfor %}<th>Action</th></tr>
  {% for pk, cells in rows %}
  <tr>{% for c in cells %}<td>{{ c }}</td>{% endfor %}
    <td><a class="btn" href="{% url 'edit' slug pk %}">Edit</a>
      <form method="post" action="{% url 'delete' slug pk %}" style="display:inline"
            onsubmit="return confirm('Delete this record?')">{% csrf_token %}<button class="red">Delete</button></form></td></tr>
  {% empty %}<tr><td>Nothing here yet. Use "Add new".</td></tr>{% endfor %}
</table></div>
{% endblock %}'''

FILES["templates/form.html"] = r'''{% extends "base.html" %}{% block content %}
<h1>{{ title }}</h1>
<div class="box"><form method="post">{% csrf_token %}{{ form.as_p }}<button>Save</button></form></div>
{% endblock %}'''

FILES["templates/assignments.html"] = r'''{% extends "base.html" %}{% block content %}
<h1>Assignments</h1>
<div class="box"><h3>Assign a device</h3>
  <form method="post">{% csrf_token %}{{ form.as_p }}<button>Assign</button></form></div>
<div class="box"><table>
  <tr><th>Device</th><th>Employee</th><th>Assigned</th><th>Returned</th></tr>
  {% for a in records %}
  <tr><td>{{ a.asset }}</td><td>{{ a.employee }}</td><td>{{ a.assigned_at|date:"d M Y" }}</td>
    <td>{% if a.returned_at %}{{ a.returned_at|date:"d M Y" }}{% else %}
      <form method="post" action="{% url 'give_back' a.pk %}">{% csrf_token %}<button>Return</button></form>{% endif %}</td></tr>
  {% endfor %}
</table></div>
{% endblock %}'''


def install():
    for name, text in FILES.items():
        path = Path(name)
        backup = Path("old_files") / name
        if path.exists() and not backup.exists():
            backup.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(path, backup)
        path.parent.mkdir(exist_ok=True)
        path.write_text(text.lstrip(), encoding="utf-8")
    print("Pages created. Old files are in old_files/")


def demo():
    """Sample (not real) records, safe to run again."""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    sys.path.insert(0, os.getcwd())
    import django
    django.setup()
    from apps.assets.models import Asset, Assignment, Category, Employee

    staff = []
    for i, dept in enumerate(["Exam", "Certificate", "Computer Cell",
                              "Accounts", "Registration", "Admin"], 1):
        person, _ = Employee.objects.get_or_create(
            employee_id=f"DEMO-{i:03}",
            defaults={"name": f"Demo Employee {i}", "email": f"demo{i}@example.com",
                      "department": dept, "designation": "Officer"})
        staff.append(person)

    number = 0
    for category, device, count in [("Laptop", "Dell Laptop", 6), ("Desktop", "HP Desktop", 4),
                                    ("Monitor", "Samsung Monitor", 3), ("Printer", "Canon Printer", 2),
                                    ("Network", "TP-Link Router", 2)]:
        cat, _ = Category.objects.get_or_create(name=category)
        for _i in range(count):
            number += 1
            item, new = Asset.objects.get_or_create(
                tag=f"DEMO-{number:03}", defaults={"name": device, "category": cat})
            if new and number % 3 == 0:
                Assignment.objects.create(asset=item, employee=staff[number % len(staff)])
    print("Sample data added.")


if __name__ == "__main__":
    if not Path("manage.py").exists():
        sys.exit("Put this file beside manage.py and run it there.")
    install()
    if "demo" in sys.argv:
        demo()
        