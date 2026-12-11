from django.contrib import admin

# accounts/admin.py
from django.contrib import admin, messages
from .models import SolicitudMedico


@admin.register(SolicitudMedico)
class SolicitudMedicoAdmin(admin.ModelAdmin):
    list_display = (
        "apellido",
        "nombre",
        "matricula",
        "especialidad",
        "usuario",
        "estado",
        "fecha_solicitud",
    )
    list_filter = ("estado", "especialidad")
    search_fields = ("nombre", "apellido", "matricula", "usuario__username")
    date_hierarchy = "fecha_solicitud"
    readonly_fields = ("fecha_solicitud",)
    ordering = ("-fecha_solicitud",)
    actions = ["accion_aprobar_solicitudes", "accion_rechazar_solicitudes"]

    @admin.action(description="Aprobar solicitudes seleccionadas y crear perfil Médico")
    def accion_aprobar_solicitudes(self, request, queryset):
        aprobadas = 0
        for solicitud in queryset:
            medico, errores = solicitud.aprobar()
            if medico:
                aprobadas += 1
            else:
                self.message_user(
                    request,
                    f"No se pudo aprobar a {solicitud.apellido}, {solicitud.nombre}: {', '.join(errores)}",
                    level=messages.ERROR,
                )
        if aprobadas:
            self.message_user(
                request,
                f"Se aprobaron {aprobadas} solicitud(es) y se crearon sus perfiles de médico.",
                level=messages.SUCCESS,
            )

    @admin.action(description="Rechazar solicitudes seleccionadas")
    def accion_rechazar_solicitudes(self, request, queryset):
        rechazadas = 0
        for solicitud in queryset:
            if solicitud.rechazar():
                rechazadas += 1
        self.message_user(
            request,
            f"Se rechazaron {rechazadas} solicitud(es).",
            level=messages.WARNING,
        )
