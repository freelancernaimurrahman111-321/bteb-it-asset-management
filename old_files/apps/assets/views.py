from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from .models import Asset


@login_required
def dashboard(request):
    return render(request, "dashboard.html", {
        "total": Asset.objects.count(),
        "available": Asset.objects.filter(status="available").count(),
        "assigned": Asset.objects.filter(status="assigned").count(),
    })
