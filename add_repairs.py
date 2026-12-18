from pathlib import Path


def change(file, old, new):
    path = Path(file)
    text = path.read_text(encoding="utf-8")
    if new in text:
        return
    if old not in text:
        raise SystemExit(f"Could not find the expected text in {file}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


views = "apps/assets/views.py"
change(views, "Employee, Service\n", "Employee, Service, Repair\n")
change(views, '"services": (Service, "Maintenance Logs",',
       '"repairs": (Repair, "Repairs",\n'
       '        ["asset", "problem", "fixed"],\n'
       '        ["asset", "problem", "reported_on", "fixed"]),\n'
       '    "services": (Service, "Services",')

change("config/urls.py", "categories|services", "categories|services|repairs")

change("templates/base.html",
       """<a href="{% url 'list' 'services' %}">Maintenance Logs</a>""",
       """<a href="{% url 'list' 'services' %}">Services</a>
  <a href="{% url 'list' 'repairs' %}">Repairs</a>""")

print("Done")