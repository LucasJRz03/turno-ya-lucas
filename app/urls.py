"""Rutas públicas de la aplicación principal."""
# app/urls

from django.urls import path
from . import views

app_name = "app"

urlpatterns = [
    path("", views.HomeView.as_view(), name="home"),
    path("medicos/", views.ListaMedicosView.as_view(), name="lista_medicos"),
    path("medicos/<int:pk>/", views.DetalleMedicoView.as_view(), name="detalle_medico"),
    path("turnos/", views.ListaTurnoView.as_view(), name="lista_turnos"),
    path("turnos/nuevo/", views.CrearTurnoView.as_view(), name="nuevo_turno"),
    path("turnos/<int:pk>/cancelar/", views.CancelarTurnoView.as_view(), name="cancelar_turno"),
    path("turnos/<int:pk>/confirmar/", views.TurnoConfirmarView.as_view(), name="confirmar_turno"),
    path(
        "turnos/<int:pk>/observaciones/",
        views.TurnoObservacionesUpdateView.as_view(),
        name="turno_observaciones",
    ),
    path("ausencias/", views.CrearListaAusenciaView.as_view(), name="gestion_ausencias"),
    path("franjas/", views.CrearListaFranjaHorariaView.as_view(), name="gestion_franjas"),
    path(
        "franjas/<int:pk>/eliminar/",
        views.EliminarFranjaHorariaView.as_view(),
        name="eliminar_franja",
    ),
    path("pacientes/", views.ListaPacienteView.as_view(), name="lista_pacientes"),
    path(
        "pacientes/<int:pk>/historial/",
        views.DetalleHistorialPacienteView.as_view(),
        name="historial_paciente",
    ),
    path("recordatorios/", views.ListaRecordatorioView.as_view(), name="recordatorios"),
    path(
        "recordatorios/<int:pk>/leido/",
        views.RecordatorioMarcarLeidoView.as_view(),
        name="recordatorio_leido",
    ),
]