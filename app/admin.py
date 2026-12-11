"""Configuración básica del admin para los modelos de la app."""

from django.contrib import admin
from .models import Medico

# app/admin.py
from django.contrib import admin, messages
from .models import (
    Ausencia,
    Especialidad,
    FranjaHoraria,
    Medico,
    ObraSocial,
    Paciente,
    Recordatorio,
    Turno,
)


class FranjaHorariaInline(admin.TabularInline):
    model = FranjaHoraria
    extra = 1


class AusenciaInline(admin.TabularInline):
    model = Ausencia
    extra = 0


@admin.register(Especialidad)
class EspecialidadAdmin(admin.ModelAdmin):
    list_display = ("nombre", "cantidad_medicos", "descripcion_corta")
    search_fields = ("nombre", "descripcion")
    ordering = ("nombre",)

    @admin.display(description="Médicos")
    def cantidad_medicos(self, obj):
        return obj.medicos.count()

    @admin.display(description="Descripción")
    def descripcion_corta(self, obj):
        if len(obj.descripcion) > 60:
            return f"{obj.descripcion[:60]}..."
        return obj.descripcion or "-"


@admin.register(ObraSocial)
class ObraSocialAdmin(admin.ModelAdmin):
    list_display = ("nombre", "requiere_token", "sitio_web", "cantidad_medicos")
    list_filter = ("requiere_token",)
    search_fields = ("nombre",)
    ordering = ("nombre",)

    @admin.display(description="Médicos adheridos")
    def cantidad_medicos(self, obj):
        return obj.medicos_disponibles.count()


@admin.register(Medico)
class MedicoAdmin(admin.ModelAdmin):
    list_display = (
        "apellido",
        "nombre",
        "matricula",
        "especialidad",
        "usuario",
        "cantidad_turnos_activos",
    )
    list_filter = ("especialidad", "obras_sociales")
    search_fields = ("nombre", "apellido", "matricula", "usuario__username")
    filter_horizontal = ("obras_sociales",)
    inlines = [FranjaHorariaInline, AusenciaInline]
    ordering = ("apellido", "nombre")

    @admin.display(description="Turnos activos")
    def cantidad_turnos_activos(self, obj):
        return obj.cantidad_turnos()


@admin.register(Paciente)
class PacienteAdmin(admin.ModelAdmin):
    list_display = ("apellido", "nombre", "dni", "email", "telefono", "obra_social", "usuario")
    list_filter = ("obra_social",)
    search_fields = ("nombre", "apellido", "dni", "email", "usuario__username")
    ordering = ("apellido", "nombre")


@admin.register(FranjaHoraria)
class FranjaHorariaAdmin(admin.ModelAdmin):
    list_display = ("medico", "dia_semana", "hora_inicio", "hora_fin")
    list_filter = ("dia_semana", "medico__especialidad")
    search_fields = ("medico__apellido", "medico__nombre", "medico__matricula")
    ordering = ("medico", "dia_semana", "hora_inicio")


@admin.register(Ausencia)
class AusenciaAdmin(admin.ModelAdmin):
    list_display = ("medico", "motivo", "fecha_inicio", "fecha_fin")
    list_filter = ("medico__especialidad", "fecha_inicio")
    search_fields = ("medico__apellido", "medico__nombre", "motivo")
    date_hierarchy = "fecha_inicio"
    ordering = ("-fecha_inicio",)


@admin.register(Turno)
class TurnoAdmin(admin.ModelAdmin):
    list_display = (
        "fecha_hora",
        "paciente",
        "medico",
        "estado",
        "creado_por",
    )
    list_filter = ("estado", "medico__especialidad", "medico")
    search_fields = (
        "paciente__apellido",
        "paciente__nombre",
        "paciente__dni",
        "medico__apellido",
        "medico__matricula",
        "motivo",
    )
    date_hierarchy = "fecha_hora"
    ordering = ("-fecha_hora",)
    actions = ["accion_confirmar_turnos", "accion_cancelar_turnos"]

    @admin.action(description="Confirmar turnos seleccionados")
    def accion_confirmar_turnos(self, request, queryset):
        confirmados = 0
        for turno in queryset:
            if turno.confirmar():
                confirmados += 1
        self.message_user(
            request,
            f"Se confirmaron {confirmados} turno(s) correctamente.",
            level=messages.SUCCESS,
        )

    @admin.action(description="Cancelar turnos seleccionados")
    def accion_cancelar_turnos(self, request, queryset):
        cancelados = 0
        for turno in queryset:
            if turno.cancelar():
                cancelados += 1
        self.message_user(
            request,
            f"Se cancelaron {cancelados} turno(s) correctamente.",
            level=messages.WARNING,
        )


@admin.register(Recordatorio)
class RecordatorioAdmin(admin.ModelAdmin):
    list_display = ("asunto", "usuario", "tipo", "leido", "fecha_envio")
    list_filter = ("tipo", "leido")
    search_fields = ("asunto", "mensaje", "usuario__username")
    date_hierarchy = "fecha_envio"
    ordering = ("-fecha_envio",)
    actions = ["marcar_seleccionados_como_leidos"]

    @admin.action(description="Marcar recordatorios seleccionados como leídos")
    def marcar_seleccionados_como_leidos(self, request, queryset):
        actualizados = queryset.update(leido=True)
        self.message_user(
            request,
            f"{actualizados} recordatorio(s) marcado(s) como leído(s).",
            level=messages.SUCCESS,
        )