"""Rutas raíz del proyecto y delegación hacia la app principal."""

from django.contrib import admin
from django.urls import path, include

admin.site.site_header = "TurnoYa - Panel de Administración"
admin.site.site_title = "Admin TurnoYa"
admin.site.index_title = "Gestión Clínica y Usuarios"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls", namespace="accounts")),
    path("", include("app.urls", namespace="app")),
]