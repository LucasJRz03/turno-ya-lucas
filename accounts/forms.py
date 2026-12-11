# accounts/forms

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from accounts.models import SolicitudMedico
from app.models import Especialidad, ObraSocial, Paciente

class BootstrapFormMixin:
    """Inyecta clases de bootstrap 5 automaticamente en todos los campos."""
    
    def _aplicar_bootstrap(self):
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault("class", "form-check-input")
            elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
                widget.attrs.setdefault("class", "form-select")
            else:
                widget.attrs.setdefault("class", "form-control")


class LoginBootstrapForm(BootstrapFormMixin, AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._aplicar_bootstrap()


class RegistroUsuarioForm(BootstrapFormMixin, UserCreationForm):
    nombre = forms.CharField(max_length=100, label="Nombre")
    apellido = forms.CharField(max_length=100, label="Apellido")
    dni = forms.CharField(max_length=15, label="DNI (sin puntos)")
    email = forms.EmailField(label="Correo electrónico")
    telefono = forms.CharField(max_length=30, required=False, label="Teléfono (opcional)")
    obra_social = forms.ModelChoiceField(
        queryset=ObraSocial.objects.all(),
        required=False,
        empty_label="Particular / Sin obra social",
        label="Obra Social",
    )

    class Meta:
        model = User
        fields = ("username", "nombre", "apellido", "dni", "email", "telefono", "obra_social")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._aplicar_bootstrap()

    def clean_dni(self):
        dni = self.cleaned_data.get("dni", "").strip()
        if not dni.isdigit() or not (7 <= len(dni) <= 9):
            raise forms.ValidationError("El DNI debe tener entre 7 y 9 dígitos numéricos.")
        if Paciente.objects.filter(dni=dni).exists():
            raise forms.ValidationError("Ya existe un paciente registrado con ese DNI.")
        return dni

    def clean_email(self):
        email = self.cleaned_data.get("email", "").strip()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Ya existe una cuenta registrada con ese correo.")
        return email


class EditarPerfilPacienteForm(BootstrapFormMixin, forms.Form):
    nombre = forms.CharField(max_length=100, label="Nombre")
    apellido = forms.CharField(max_length=100, label="Apellido")
    dni = forms.CharField(max_length=15, label="DNI")
    email = forms.EmailField(label="Correo electrónico")
    telefono = forms.CharField(max_length=30, required=False, label="Teléfono")
    obra_social = forms.ModelChoiceField(
        queryset=ObraSocial.objects.all(),
        required=False,
        empty_label="Particular / Sin obra social",
        label="Obra Social",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._aplicar_bootstrap()


class SolicitudMedicoForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = SolicitudMedico
        fields = ("nombre", "apellido", "matricula", "especialidad")
        labels = {
            "nombre": "Nombre profesional",
            "apellido": "Apellido profesional",
            "matricula": "Número de matrícula",
            "especialidad": "Especialidad",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._aplicar_bootstrap()