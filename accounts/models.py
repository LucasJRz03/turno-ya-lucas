# accounts/models.py
from django.conf import settings
from django.contrib.auth.models import Group
from django.db import models
from app.models import Especialidad, Medico


class SolicitudMedico(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        APROBADA = "aprobada", "Aprobada"
        RECHAZADA = "rechazada", "Rechazada"

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="solicitudes_medico",
    )
    nombre = models.CharField(max_length=100)
    apellido = models.CharField(max_length=100)
    matricula = models.CharField(max_length=20)
    especialidad = models.ForeignKey(
        Especialidad,
        on_delete=models.PROTECT,
        related_name="solicitudes",
    )
    estado = models.CharField(
        max_length=20,
        choices=Estado.choices,
        default=Estado.PENDIENTE,
    )
    fecha_solicitud = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Solicitud de Médico"
        verbose_name_plural = "Solicitudes de Médicos"
        ordering = ["-fecha_solicitud"]

    def __str__(self):
        return f"Solicitud {self.apellido}, {self.nombre} ({self.matricula}) - {self.get_estado_display()}"

    def aprobar(self):
        """Aprueba la solicitud, crea el perfil Medico vinculado al User y lo suma al grupo Medicos."""
        if self.estado != self.Estado.PENDIENTE:
            return None, ["Solo se pueden aprobar solicitudes en estado pendiente."]

        medico, errors = Medico.new(
            nombre=self.nombre,
            apellido=self.apellido,
            matricula=self.matricula,
            especialidad=self.especialidad,
            usuario=self.usuario,
        )
        if errors:
            return None, errors

        self.estado = self.Estado.APROBADA
        self.save()

        grupo_medicos, _ = Group.objects.get_or_create(name="Medicos")
        self.usuario.groups.add(grupo_medicos)
        return medico, []

    def rechazar(self) -> bool:
        if self.estado != self.Estado.PENDIENTE:
            return False
        self.estado = self.Estado.RECHAZADA
        self.save()
        return True

    @classmethod
    def validate(cls, usuario, nombre: str, apellido: str, matricula: str, especialidad) -> list[str]:
        errors = []
        if usuario is None:
            errors.append("El usuario es obligatorio.")
        if not nombre or not str(nombre).strip():
            errors.append("El nombre es obligatorio.")
        if not apellido or not str(apellido).strip():
            errors.append("El apellido es obligatorio.")
        if not matricula or not str(matricula).strip():
            errors.append("La matrícula es obligatoria.")
        if especialidad is None:
            errors.append("Debe seleccionar una especialidad.")
        return errors

    @classmethod
    def new(cls, usuario, nombre: str, apellido: str, matricula: str, especialidad: Especialidad):
        errors = cls.validate(usuario, nombre, apellido, matricula, especialidad)
        if usuario and cls.objects.filter(usuario=usuario, estado=cls.Estado.PENDIENTE).exists():
            errors.append("Ya tenés una solicitud pendiente de revisión.")
        if matricula and Medico.objects.filter(matricula__iexact=str(matricula).strip()).exists():
            errors.append("Ya existe un médico registrado con esa matrícula.")

        if errors:
            return None, errors

        instancia = cls.objects.create(
            usuario=usuario,
            nombre=str(nombre).strip(),
            apellido=str(apellido).strip(),
            matricula=str(matricula).strip(),
            especialidad=especialidad,
        )
        return instancia, []

    def update(self, **kwargs) -> list[str]:
        nombre = kwargs.get("nombre", self.nombre)
        apellido = kwargs.get("apellido", self.apellido)
        matricula = kwargs.get("matricula", self.matricula)
        especialidad = kwargs.get("especialidad", self.especialidad)

        errors = self.validate(self.usuario, nombre, apellido, matricula, especialidad)
        if errors:
            return errors

        self.nombre = str(nombre).strip()
        self.apellido = str(apellido).strip()
        self.matricula = str(matricula).strip()
        self.especialidad = especialidad
        self.save()
        return []