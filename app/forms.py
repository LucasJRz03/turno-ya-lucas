# app/forms
from django import forms
from django.utils import timezone

from accounts.forms import BootstrapFormMixin
from app.models import Ausencia, FranjaHoraria, Medico, Paciente, Turno


class TurnoForm(BootstrapFormMixin, forms.ModelForm):
    fecha_hora = forms.DateTimeField(
        label="Fecha y hora del turno",
        widget=forms.DateTimeInput(
            attrs={"type": "datetime-local"},
            format="%Y-%m-%dT%H:%M",
        ),
        input_formats=["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M"],
    )

    class Meta:
        model = Turno
        fields = ("medico", "fecha_hora", "motivo")
        labels = {
            "medico": "Médico",
            "motivo": "Motivo de la consulta",
        }
        widgets = {
            "motivo": forms.Textarea(attrs={"rows": 3, "placeholder": "Describí brevemente el motivo..."}),
        }

    def __init__(self, *args, **kwargs):
        medico_inicial = kwargs.pop("medico_inicial", None)
        super().__init__(*args, **kwargs)
        self.fields["medico"].queryset = Medico.objects.select_related("especialidad").all()
        if medico_inicial:
            self.fields["medico"].initial = medico_inicial
        self._aplicar_bootstrap()

    def clean_fecha_hora(self):
        fecha_hora = self.cleaned_data.get("fecha_hora")
        if fecha_hora and timezone.is_naive(fecha_hora):
            fecha_hora = timezone.make_aware(fecha_hora)
        if fecha_hora and fecha_hora <= timezone.now():
            raise forms.ValidationError("La fecha y hora del turno deben ser futuras.")
        return fecha_hora


class TurnoObservacionesForm(BootstrapFormMixin, forms.ModelForm):
    """Opcional 4: Formulario para que el médico registre notas en el historial clínico."""

    class Meta:
        model = Turno
        fields = ("observaciones",)
        labels = {
            "observaciones": "Observaciones clínicas / Evolución",
        }
        widgets = {
            "observaciones": forms.Textarea(
                attrs={"rows": 4, "placeholder": "Diagnóstico, indicaciones o evolución del paciente..."}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._aplicar_bootstrap()


class AusenciaForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Ausencia
        fields = ("motivo", "fecha_inicio", "fecha_fin")
        labels = {
            "motivo": "Motivo de la ausencia",
            "fecha_inicio": "Fecha de inicio",
            "fecha_fin": "Fecha de finalización",
        }
        widgets = {
            "fecha_inicio": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "fecha_fin": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._aplicar_bootstrap()

    def clean(self):
        cleaned = super().clean()
        inicio = cleaned.get("fecha_inicio")
        fin = cleaned.get("fecha_fin")
        if inicio and fin and fin < inicio:
            self.add_error("fecha_fin", "La fecha de fin no puede ser anterior a la de inicio.")
        return cleaned


class FranjaHorariaForm(BootstrapFormMixin, forms.ModelForm):
    """Opcional 2: Formulario de franjas horarias de atención del médico."""

    class Meta:
        model = FranjaHoraria
        fields = ("dia_semana", "hora_inicio", "hora_fin")
        labels = {
            "dia_semana": "Día de la semana",
            "hora_inicio": "Hora de inicio",
            "hora_fin": "Hora de fin",
        }
        widgets = {
            "hora_inicio": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
            "hora_fin": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._aplicar_bootstrap()

    def clean(self):
        cleaned = super().clean()
        inicio = cleaned.get("hora_inicio")
        fin = cleaned.get("hora_fin")
        if inicio and fin and fin <= inicio:
            self.add_error("hora_fin", "La hora de fin debe ser posterior a la hora de inicio.")
        return cleaned