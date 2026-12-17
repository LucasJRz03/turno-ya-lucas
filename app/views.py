"""Vistas iniciales para navegar médicos y pantalla de inicio."""

#app/views

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, DetailView, ListView, TemplateView, UpdateView

from app.forms import AusenciaForm, FranjaHorariaForm, TurnoForm, TurnoObservacionesForm
from app.models import (
    Ausencia,
    Especialidad,
    FranjaHoraria,
    Medico,
    Paciente,
    Recordatorio,
    Turno,
)


class MedicoRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return hasattr(self.request.user, "medico")

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            messages.error(self.request, "Acceso exclusivo para profesionales médicos.")
            return redirect("app:home")
        return super().handle_no_permission()


class PacienteRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return hasattr(self.request.user, "paciente") and not hasattr(self.request.user, "medico")

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            messages.error(self.request, "Necesitás un perfil de paciente para realizar esta acción.")
            return redirect("app:home")
        return super().handle_no_permission()


class StaffOrMedicoRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        user = self.request.user
        return user.is_staff or user.is_superuser or hasattr(user, "medico")

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            messages.error(self.request, "No tenés permisos para ver el listado de pacientes.")
            return redirect("app:home")
        return super().handle_no_permission()

class HomeView(LoginRequiredMixin, TemplateView):
    """Panel principal con estadísticas generales del sistema."""

    template_name = "clinica/home.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        hoy = timezone.localdate()
        user = self.request.user

        ctx["total_medicos"] = Medico.objects.count()
        ctx["total_pacientes"] = Paciente.objects.count()
        ctx["total_especialidades"] = Especialidad.objects.count()
        ctx["recordatorios_no_leidos"] = Recordatorio.objects.filter(
            usuario=user, leido=False
        ).count()

        if hasattr(user, "medico") and not user.is_staff:
            turnos_base = Turno.objects.filter(medico=user.medico)
            ctx["proximos_turnos"] = (
                turnos_base.filter(fecha_hora__gte=timezone.now())
                .exclude(estado=Turno.Estado.CANCELADO)
                .select_related("paciente", "paciente__obra_social")[:5]
            )
        elif hasattr(user, "paciente") and not user.is_staff:
            turnos_base = Turno.objects.filter(paciente=user.paciente)
            ctx["proximos_turnos"] = (
                turnos_base.filter(fecha_hora__gte=timezone.now())
                .exclude(estado=Turno.Estado.CANCELADO)
                .select_related("medico", "medico__especialidad")[:5]
            )
        else:
            turnos_base = Turno.objects.all()
            ctx["proximos_turnos"] = (
                turnos_base.filter(fecha_hora__gte=timezone.now())
                .exclude(estado=Turno.Estado.CANCELADO)
                .select_related("medico", "paciente")[:5]
            )
            
        ctx["turnos_hoy"] = (
            turnos_base.filter(fecha_hora__date=hoy)
            .exclude(estado=Turno.Estado.CANCELADO)
            .count()
        )
        ctx["turnos_pendientes_count"] = turnos_base.filter(
            estado__in=[Turno.Estado.PENDIENTE, Turno.Estado.REPROGRAMADO_PENDIENTE]
        ).count()
        
        return ctx

class ListaMedicosView(LoginRequiredMixin, ListView):
    """Lista todos los médicos."""

    model = Medico
    template_name = "clinica/lista_medicos.html"
    context_object_name = "medicos"

    def get_queryset(self):
        qs = (
            Medico.objects.select_related("especialidad")
            .prefetch_related("obras_sociales")
            .order_by("apellido", "nombre")
        )
        especialidad_id = self.request.GET.get("especialidad")
        busqueda = self.request.GET.get("q", "").strip()
        if especialidad_id:
            qs = qs.filter(especialidad_id=especialidad_id)
        if busqueda:
            qs = qs.filter(
                Q(nombre__icontains=busqueda)
                | Q(apellido__icontains=busqueda)
                | Q(matricula__icontains=busqueda)
            )
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["especialidades"] = Especialidad.objects.all()
        ctx["especialidad_seleccionada"] = self.request.GET.get("especialidad", "")
        ctx["busqueda"] = self.request.GET.get("q", "")
        return ctx

class DetalleMedicoView(LoginRequiredMixin, DetailView):
    model = Medico
    template_name = "clinica/detalle_medico.html"
    context_object_name = "medico"

    def get_queryset(self):
        return Medico.objects.select_related("especialidad").prefetch_related(
            "obras_sociales", "franjas", "ausencias"
        )

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        hoy = timezone.localdate()
        ctx["ausencias_vigentes"] = self.object.ausencias.filter(fecha_fin__gte=hoy).order_by(
            "fecha_inicio"
        )
        ctx["franjas"] = self.object.franjas.all()
        return ctx

class CrearTurnoView(PacienteRequiredMixin, CreateView):
    model = Turno
    form_class = TurnoForm
    template_name = "clinica/nuevo_turno.html"
    success_url = reverse_lazy("app:lista_turnos")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        medico_id = self.request.GET.get("medico")
        if medico_id:
            kwargs["medico_inicial"] = Medico.objects.filter(pk=medico_id).first()
        return kwargs

    def form_valid(self, form):
        turno, errores = Turno.new(
            medico=form.cleaned_data["medico"],
            paciente=self.request.user.paciente,
            fecha_hora=form.cleaned_data["fecha_hora"],
            motivo=form.cleaned_data["motivo"],
            creado_por=self.request.user,
        )
        if errores:
            for err in errores:
                form.add_error(None, err)
            return self.form_invalid(form)

        messages.success(
            self.request,
            f"Turno solicitado con Dr./Dra. {turno.medico.nombre_completo()}.",
        )
        return redirect(self.success_url)

class ListaTurnoView(LoginRequiredMixin, ListView):
    model = Turno
    template_name = "clinica/lista_turnos.html"
    context_object_name = "turnos"
    paginate_by = 15

    def get_queryset(self):
        user = self.request.user
        qs = Turno.objects.select_related(
            "medico", "medico__especialidad", "paciente", "paciente__obra_social"
        ).order_by("-fecha_hora")

        if hasattr(user, "medico") and not user.is_staff:
            qs = qs.filter(medico=user.medico)
        elif hasattr(user, "paciente") and not user.is_staff:
            qs = qs.filter(paciente=user.paciente)

        estado = self.request.GET.get("estado")
        if estado:
            qs = qs.filter(estado=estado)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["estados"] = Turno.Estado.choices
        ctx["estado_seleccionado"] = self.request.GET.get("estado", "")
        ctx["es_medico"] = hasattr(self.request.user, "medico")
        return ctx

class CancelarTurnoView(LoginRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        messages.info(request, "Usá el botón correspondiente en la lista de turnos para realizar esta acción.")
        return redirect("app:lista_turnos")

    def post(self, request, pk):
        turno = get_object_or_404(Turno, pk=pk)
        user = request.user
        es_dueno_paciente = hasattr(user, "paciente") and turno.paciente == user.paciente
        es_dueno_medico = hasattr(user, "medico") and turno.medico == user.medico

        if not (es_dueno_paciente or es_dueno_medico or user.is_staff):
            messages.error(request, "No tenés permiso para cancelar este turno.")
            return redirect("app:lista_turnos")

        if turno.cancelar():
            messages.warning(request, "El turno fue cancelado.")
        else:
            messages.info(request, "El turno ya se encontraba cancelado.")
        return redirect("app:lista_turnos")

class TurnoConfirmarView(LoginRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        messages.info(request, "Usá el botón correspondiente en la lista de turnos para realizar esta acción.")
        return redirect("app:lista_turnos")
    
    def post(self, request, pk):
        turno = get_object_or_404(Turno, pk=pk)
        user = request.user
        es_dueno_medico = hasattr(user, "medico") and turno.medico == user.medico
        es_paciente_reprogramado = (
            hasattr(user, "paciente")
            and turno.paciente == user.paciente
            and turno.estado == Turno.Estado.REPROGRAMADO_PENDIENTE
        )

        if not (es_dueno_medico or es_paciente_reprogramado or user.is_staff):
            messages.error(request, "No tenés permiso para confirmar este turno.")
            return redirect("app:lista_turnos")

        if turno.confirmar():
            messages.success(request, "El turno ha sido confirmado.")
        else:
            messages.error(request, "No se puede confirmar un turno cancelado.")
        return redirect("app:lista_turnos")

class TurnoObservacionesUpdateView(MedicoRequiredMixin, UpdateView):
    model = Turno
    form_class = TurnoObservacionesForm
    template_name = "clinica/turno_observaciones.html"

    def get_queryset(self):
        return Turno.objects.filter(medico=self.request.user.medico)

    def form_valid(self, form):
        errores = self.object.update(observaciones=form.cleaned_data["observaciones"])
        if errores:
            for err in errores:
                form.add_error(None, err)
            return self.form_invalid(form)
        messages.success(self.request, "Observaciones clínicas guardadas en el historial.")
        return redirect("app:historial_paciente", pk=self.object.paciente.pk)

class CrearListaAusenciaView(MedicoRequiredMixin, CreateView):
    model = Ausencia
    form_class = AusenciaForm
    template_name = "clinica/gestion_ausencias.html"
    success_url = reverse_lazy("app:gestion_ausencias")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["ausencias"] = self.request.user.medico.ausencias.all()
        return ctx

    def form_valid(self, form):
        ausencia, errores = Ausencia.new(
            medico=self.request.user.medico,
            motivo=form.cleaned_data["motivo"],
            fecha_inicio=form.cleaned_data["fecha_inicio"],
            fecha_fin=form.cleaned_data["fecha_fin"],
        )
        if errores:
            for err in errores:
                form.add_error(None, err)
            return self.form_invalid(form)

        messages.success(
            self.request,
            "Ausencia registrada. Los turnos afectados fueron reprogramados automáticamente.",
        )
        return redirect(self.success_url)

class CrearListaFranjaHorariaView(MedicoRequiredMixin, CreateView):
    model = FranjaHoraria
    form_class = FranjaHorariaForm
    template_name = "clinica/gestion_franjas.html"
    success_url = reverse_lazy("app:gestion_franjas")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["franjas"] = self.request.user.medico.franjas.all()
        return ctx

    def form_valid(self, form):
        franja, errores = FranjaHoraria.new(
            medico=self.request.user.medico,
            dia_semana=form.cleaned_data["dia_semana"],
            hora_inicio=form.cleaned_data["hora_inicio"],
            hora_fin=form.cleaned_data["hora_fin"],
        )
        if errores:
            for err in errores:
                form.add_error(None, err)
            return self.form_invalid(form)

        messages.success(self.request, "Franja horaria agregada correctamente.")
        return redirect(self.success_url)

class EliminarFranjaHorariaView(MedicoRequiredMixin, View):
    def post(self, request, pk):
        franja = get_object_or_404(FranjaHoraria, pk=pk, medico=request.user.medico)
        franja.delete()
        messages.info(request, "Franja horaria eliminada.")
        return redirect("app:gestion_franjas")

class ListaPacienteView(StaffOrMedicoRequiredMixin, ListView):
    model = Paciente
    template_name = "clinica/lista_pacientes.html"
    context_object_name = "pacientes"
    paginate_by = 20

    def get_queryset(self):
        user = self.request.user
        qs = Paciente.objects.select_related("obra_social").annotate(
            total_turnos=Count("turnos")
        )
        # Si es médico (y no staff), ve los pacientes que atendió o tiene agendados
        if hasattr(user, "medico") and not user.is_staff:
            qs = qs.filter(turnos__medico=user.medico).distinct()

        busqueda = self.request.GET.get("q", "").strip()
        if busqueda:
            qs = qs.filter(
                Q(nombre__icontains=busqueda)
                | Q(apellido__icontains=busqueda)
                | Q(dni__icontains=busqueda)
            )
        return qs.order_by("apellido", "nombre")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["busqueda"] = self.request.GET.get("q", "")
        return ctx

class DetalleHistorialPacienteView(StaffOrMedicoRequiredMixin, DetailView):
    model = Paciente
    template_name = "clinica/historial_paciente.html"
    context_object_name = "paciente"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        turnos = self.object.turnos.select_related("medico", "medico__especialidad").order_by(
            "-fecha_hora"
        )
        if hasattr(self.request.user, "medico") and not self.request.user.is_staff:
            turnos = turnos.filter(medico=self.request.user.medico)
        ctx["turnos_historial"] = turnos
        return ctx

class ListaRecordatorioView(LoginRequiredMixin, ListView):
    model = Recordatorio
    template_name = "clinica/recordatorios.html"
    context_object_name = "recordatorios"
    paginate_by = 15

    def get_queryset(self):
        return Recordatorio.objects.filter(usuario=self.request.user).select_related("turno")

class RecordatorioMarcarLeidoView(LoginRequiredMixin, View):
    def post(self, request, pk):
        recordatorio = get_object_or_404(Recordatorio, pk=pk, usuario=request.user)
        recordatorio.marcar_como_leido()
        messages.success(request, "Notificación marcada como leída.")
        return redirect("app:recordatorios")