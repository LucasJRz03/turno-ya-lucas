# accounts/views
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import Group
from django.contrib.auth.views import LoginView, LogoutView
from django.db import transaction
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, FormView, TemplateView

from accounts.forms import (
    EditarPerfilPacienteForm,
    LoginBootstrapForm,
    RegistroUsuarioForm,
    SolicitudMedicoForm,
)
from accounts.models import SolicitudMedico
from app.models import Paciente


class UsuarioLoginView(LoginView):
    template_name = "registration/login.html"
    authentication_form = LoginBootstrapForm
    redirect_authenticated_user = True

    def get_success_url(self):
        redirect_to = self.get_redirect_url()
        if redirect_to:
            return redirect_to
        if self.request.user.is_staff or self.request.user.is_superuser:
            return reverse_lazy("admin:index")
        return reverse_lazy("app:home")


class UsuarioLogoutView(LogoutView):
    next_page = reverse_lazy("accounts:login")


class RegistroUsuarioView(FormView):
    template_name = "registration/registro.html"
    form_class = RegistroUsuarioForm
    success_url = reverse_lazy("app:home")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("app:home")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        with transaction.atomic():
            user = form.save(commit=False)
            user.first_name = form.cleaned_data["nombre"]
            user.last_name = form.cleaned_data["apellido"]
            user.email = form.cleaned_data["email"]
            user.save()

            grupo_pacientes, _ = Group.objects.get_or_create(name="Pacientes")
            user.groups.add(grupo_pacientes)

            paciente, errores = Paciente.new(
                usuario=user,
                nombre=form.cleaned_data["nombre"],
                apellido=form.cleaned_data["apellido"],
                dni=form.cleaned_data["dni"],
                email=form.cleaned_data["email"],
                telefono=form.cleaned_data.get("telefono", ""),
                obra_social=form.cleaned_data.get("obra_social"),
            )
            if errores:
                transaction.set_rollback(True)
                for err in errores:
                    form.add_error(None, err)
                return self.form_invalid(form)

        login(self.request, user)
        messages.success(self.request, f"¡Bienvenido/a a TurnoYa, {paciente.nombre}!")
        return super().form_valid(form)


class PerfilUsuarioView(LoginRequiredMixin, TemplateView):
    template_name = "accounts/perfil.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user = self.request.user
        ctx["paciente"] = getattr(user, "paciente", None)
        ctx["medico"] = getattr(user, "medico", None)
        ctx["solicitudes"] = user.solicitudes_medico.select_related("especialidad").all()
        ctx["tiene_solicitud_pendiente"] = user.solicitudes_medico.filter(
            estado=SolicitudMedico.Estado.PENDIENTE
        ).exists()
        return ctx


class EditarPerfilView(LoginRequiredMixin, FormView):
    template_name = "accounts/editar_perfil.html"
    form_class = EditarPerfilPacienteForm
    success_url = reverse_lazy("accounts:perfil")

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not hasattr(request.user, "paciente"):
            messages.warning(request, "Tu usuario no posee un perfil de paciente editable.")
            return redirect("accounts:perfil")
        return super().dispatch(request, *args, **kwargs)

    def get_initial(self):
        pac = self.request.user.paciente
        return {
            "nombre": pac.nombre,
            "apellido": pac.apellido,
            "dni": pac.dni,
            "email": pac.email,
            "telefono": pac.telefono,
            "obra_social": pac.obra_social,
        }

    def form_valid(self, form):
        pac = self.request.user.paciente
        errores = pac.update(**form.cleaned_data)
        if errores:
            for err in errores:
                form.add_error(None, err)
            return self.form_invalid(form)

        self.request.user.first_name = pac.nombre
        self.request.user.last_name = pac.apellido
        self.request.user.email = pac.email
        self.request.user.save()

        messages.success(self.request, "Perfil actualizado correctamente.")
        return super().form_valid(form)


class SolicitarMedicoView(LoginRequiredMixin, CreateView):
    model = SolicitudMedico
    form_class = SolicitudMedicoForm
    template_name = "accounts/solicitar_medico.html"
    success_url = reverse_lazy("accounts:perfil")

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if hasattr(request.user, "medico"):
            messages.info(request, "Ya contás con un perfil médico activo.")
            return redirect("accounts:perfil")
        return super().dispatch(request, *args, **kwargs)

    def get_initial(self):
        return {
            "nombre": self.request.user.first_name,
            "apellido": self.request.user.last_name,
        }

    def form_valid(self, form):
        solicitud, errores = SolicitudMedico.new(
            usuario=self.request.user,
            nombre=form.cleaned_data["nombre"],
            apellido=form.cleaned_data["apellido"],
            matricula=form.cleaned_data["matricula"],
            especialidad=form.cleaned_data["especialidad"],
        )
        if errores:
            for err in errores:
                form.add_error(None, err)
            return self.form_invalid(form)

        messages.success(
            self.request,
            "Solicitud enviada. Un administrador revisará tu matrícula para habilitar el perfil médico.",
        )
        return redirect(self.success_url)