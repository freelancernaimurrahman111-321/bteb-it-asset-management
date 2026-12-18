from django.contrib import admin
from django.contrib.auth import views as auth
from django.urls import path, register_converter
from apps.assets import views


class Page:
    regex = "employees|devices|categories|services|repairs"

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
