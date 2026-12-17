"""Modelos de dominio de TurnoYa."""

from __future__ import annotations
from datetime    import timedelta
from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

class Especialidad(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    descripcion = models.TextField(blank=True, default="")

    class Meta: 
        verbose_name = "Especialidad"
        verbose_name_plural = "Especialidades"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre

    @classmethod
    def validate(cls, nombre: str, descripcion: str = "") -> list[str]:
        errors = []
        if not nombre or not str(nombre).strip():
            errors.append("El nombre de la especialidad es obligatorio.")
        elif len(str(nombre).strip()) > 100:
            errors.append("El nombre de la especialidad no puede superar los 100 caracteres.")
        return errors

    @classmethod
    def new(cls, nombre: str, descripcion: str = ""):
        errors = cls.validate(nombre, descripcion)
        if nombre and cls.objects.filter(nombre__iexact=str(nombre).strip()).exists():
            errors.append("Ya existe una especialidad con ese nombre.")
        if errors:
            return None, errors

        instancia = cls.objects.create(
            nombre=str(nombre).strip(),
            descripcion=str(descripcion).strip() if descripcion else "",
        )
        return instancia, []

    def update(self, **kwargs) -> list[str]:
        nombre = kwargs.get("nombre", self.nombre)
        descripcion = kwargs.get("descripcion", self.descripcion)

        errors = self.validate(nombre, descripcion)
        if (
            nombre
            and Especialidad.objects.filter(nombre__iexact=str(nombre).strip())
            .exclude(pk=self.pk)
            .exists()
        ):
            errors.append("Ya existe otra especialidad con ese nombre.")

        if errors:
            return errors

        self.nombre = str(nombre).strip()
        self.descripcion = str(descripcion).strip() if descripcion else ""
        self.save()
        return []

class ObraSocial(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    sitio_web = models.URLField(blank=True, default="")
    requiere_token = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Obra Social"
        verbose_name_plural = "Obras Sociales"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre

    @classmethod
    def validate(cls, nombre: str, sitio_web: str = "", requiere_token: bool = False) -> list[str]:
        errors = []
        if not nombre or not str(nombre).strip():
            errors.append("El nombre de la obra social es obligatorio.")
        elif len(str(nombre).strip()) > 100:
            errors.append("El nombre de la obra social no puede superar los 100 caracteres.")
        if not isinstance(requiere_token, bool):
            errors.append("El campo 'requiere_token' debe ser booleano.")
        return errors

    @classmethod
    def new(cls, nombre: str, sitio_web: str = "", requiere_token: bool = False):
        errors = cls.validate(nombre, sitio_web, requiere_token)
        if nombre and cls.objects.filter(nombre__iexact=str(nombre).strip()).exists():
            errors.append("Ya existe una obra social con ese nombre.")
        if errors:
            return None, errors

        instancia = cls.objects.create(
            nombre=str(nombre).strip(),
            sitio_web=str(sitio_web).strip() if sitio_web else "",
            requiere_token=requiere_token,
        )
        return instancia, []

    def update(self, **kwargs) -> list[str]:
        nombre = kwargs.get("nombre", self.nombre)
        sitio_web = kwargs.get("sitio_web", self.sitio_web)
        requiere_token = kwargs.get("requiere_token", self.requiere_token)

        errors = self.validate(nombre, sitio_web, requiere_token)
        if (
            nombre
            and ObraSocial.objects.filter(nombre__iexact=str(nombre).strip())
            .exclude(pk=self.pk)
            .exists()
        ):
            errors.append("Ya existe otra obra social con ese nombre.")

        if errors:
            return errors

        self.nombre = str(nombre).strip()
        self.sitio_web = str(sitio_web).strip() if sitio_web else ""
        self.requiere_token = requiere_token
        self.save()
        return []   

class Medico(models.Model):
    """Representa a un profesional médico disponible para turnos."""

    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="medico",
        null=True,
        blank=True,
    )
    nombre = models.CharField(max_length=100)
    apellido = models.CharField(max_length=100)
    matricula = models.CharField(max_length=20, unique=True)
    especialidad = models.ForeignKey(
        Especialidad,
        on_delete=models.PROTECT,
        related_name="medicos",
    )
    obras_sociales = models.ManyToManyField(
        ObraSocial,
        related_name="medicos_disponibles",
        blank=True,
    )

    class Meta: 
        verbose_name = "Médico"
        verbose_name_plural = "Médicos"
        ordering = ["apellido", "nombre"]

    def __str__(self):
        return f"Dr./Dra. {self.apellido}, {self.nombre} ({self.especialidad.nombre})"

    def nombre_completo(self):
        return f"{self.nombre} {self.apellido}"

    def cantidad_turnos(self):
        return self.turnos.exclude(estado=Turno.Estado.CANCELADO).count()

    def esta_ausente_en(self, fecha) -> bool: 
        """Verifica si el médico tiene declarada una ausencia que cubra la fecha dada"""
        if hasattr(fecha, "date"):
            fecha = fecha.date()
        return self.ausencias.filter(fecha_inicio__lte=fecha, fecha_fin__gte=fecha).exists()

    def atiende_en_franja(self, fecha_hora) -> bool: 
        """Verifica si el médico tiene una franj horaria activa para ese día y hora. Si el médico aún no configuró franjas, se permite operar (compatibilidad)."""
        if not self.franjas.exists():
            return True
        fecha_local = timezone.localtime(fecha_hora) if timezone.is_aware(fecha_hora) else fecha_hora
        dia = fecha_local.weekday()
        hora = fecha_local.time()
        return self.franjas.filter(
            dia_semana=dia,
            hora_inicio__lte=hora,
            hora_fin__gt=hora,
        ).exists()

    def atiende_obra_social(self, obra_social) -> bool:
        """Indica si el médico atiende por la obra social dada."""
        if obra_social is None:
            return False
        return self.obras_sociales.filter(pk=obra_social.pk).exists()

    @classmethod
    def validate(cls, nombre, apellido, matricula, especialidad):
        """
        Valida los datos del médico. Retorna una lista de errores.
        Si la lista está vacía, los datos son válidos.
        """
        errors = []
        if not nombre or not str(nombre).strip():
            errors.append("El nombre del médico es obligatorio.")
        if not apellido or not str(apellido).strip():
            errors.append("El apellido del médico es obligatorio.")
        if not matricula or not str(matricula).strip():
            errors.append("La matricula es obligatoria.")
        elif len(str(matricula).strip()) > 20:
            errors.append("La matricula no puede superar los 20 caracteres.")
        if especialidad is None:
            errors.append("La especialidad es obligatoria.")
        return errors

    @classmethod
    def new(cls, nombre, apellido, matricula, especialidad, usuario=None, obras_sociales=None):
        """
        Crea y persiste un nuevo médico si los datos son válidos.
        Retorna (instancia, errors). Si hay errores, instancia es None.
        """
        errors = cls.validate(nombre, apellido, matricula, especialidad)
        if matricula and cls.objects.filter(matricula__iexact=str(matricula).strip()).exists():
            errors.append("Ya existe un médico registrado con esa matricula.")
        if usuario and cls.objects.filter(usuario=usuario).exists():
            errors.append("Este usuario y tiene un perfil de médico asignado.")

        if errors:
            return None, errors

        instancia = cls.objects.create(
            usuario=usuario,
            nombre=str(nombre).strip(),
            apellido=str(apellido).strip(),
            matricula=str(matricula).strip(),
            especialidad=especialidad,
        )
        if obras_sociales is not None:
            instancia.obras_sociales.set(obras_sociales)
        return instancia, []

    def update(self, **kwargs):
        """
        Actualiza los datos del médico si los datos son válidos.
        Retorna una lista de errores. Si está vacía, la actualización fue exitosa.
        """
        nombre = kwargs.get("nombre", self.nombre)
        apellido = kwargs.get("apellido", self.apellido)
        matricula = kwargs.get("matricula", self.matricula)
        especialidad = kwargs.get("especialidad", self.especialidad)
        usuario = kwargs.get("usuario", self.usuario)

        errors = self.validate(nombre, apellido, matricula, especialidad)
        if (
            matricula
            and Medico.objects.filter(matricula__iexact=str(matricula).strip())
            .exclude(pk=self.pk)
            .exists()
        ):
            errors.append("Ya existe otro médico con esa matrícula.")
        if (
            usuario
            and Medico.objects.filter(usuario=usuario).exclude(pk=self.pk).exists()
        ):
            errors.append("Ese usuario ya está vinculado a otro médico.")

        if errors:
            return errors

        self.nombre = str(nombre).strip()
        self.apellido = str(apellido).strip()
        self.matricula = str(matricula).strip()
        self.especialidad = especialidad
        self.usuario = usuario
        self.save()

        if "obras_sociales" in kwargs and kwargs["obras_sociales"] is not None:
            self.obras_sociales.set(kwargs["obras_sociales"])
        return []

class Paciente(models.Model):
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="paciente",
    )
    nombre = models.CharField(max_length=100)
    apellido = models.CharField(max_length=100)
    dni = models.CharField(max_length=15, unique=True)
    email = models.EmailField()
    telefono = models.CharField(max_length=30, blank=True, default="")
    obra_social = models.ForeignKey(
        ObraSocial,
        on_delete=models.SET_NULL,
        related_name="afiliados",
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name = "Paciente"
        verbose_name_plural = "Pacientes"
        ordering = ["apellido", "nombre"]

    def __str__(self):
        return f"{self.apellido}, {self.nombre} (DNI: {self.dni})"

    def nombre_completo(self):
        return f"{self.nombre} {self.apellido}"

    @classmethod
    def validate(cls, nombre, apellido, dni, email, usuario=None, telefono=None):
        errors = []
        if not nombre or not str(nombre).strip():
            errors.append("El nombre del paciente es obligatorio.")
        if not apellido or not str(apellido).strip():
            errors.append("El apellido del paciente es obligatorio.")
        if not dni or not str(dni).strip():
            errors.append("El DNI es obligatorio.")
        else:
            dni_limpio = str(dni).strip()
            if not dni_limpio.isdigit() or not (7 <= len(dni_limpio) <= 9):
                errors.append("El DNI debe contener entre 7 y 9 dígitos numéricos.")
        if not email or "@" not in str(email):
            errors.append("Debe ingresar un correo electrónico válido.")
        if usuario is None:
            errors.append("El paciente debe estar asociado a un usuario.")
        if telefono:
            telefono_limpio = str(telefono).replace(' ', '').replace('-', '').replace('+', '')
            if not telefono_limpio.isdigit():
                errors.append("El teléfono solo debe contener números, espacios, guiones y +.")     
        return errors

    @classmethod
    def new(cls, usuario, nombre, apellido, dni, email, telefono=None, obra_social: ObraSocial | None = None,
    ):
        errors = cls.validate(nombre, apellido, dni, email, usuario=usuario, telefono=telefono)
        if dni and cls.objects.filter(dni=str(dni).strip()).exists():
            errors.append("Ya existe un paciente registrado con ese DNI.")
        if usuario and cls.objects.filter(usuario=usuario).exists():
            errors.append("Este usuario ya posee un perfil de paciente.")

        if errors:
            return None, errors

        instancia = cls.objects.create(
            usuario=usuario,
            nombre=str(nombre).strip(),
            apellido=str(apellido).strip(),
            dni=str(dni).strip(),
            email=str(email).strip(),
            telefono=str(telefono).strip() if telefono else "",
            obra_social=obra_social,
        )
        return instancia, []

    def update(self, **kwargs) -> list[str]:
        nombre = kwargs.get("nombre", self.nombre)
        apellido = kwargs.get("apellido", self.apellido)
        dni = kwargs.get("dni", self.dni)
        email = kwargs.get("email", self.email)
        telefono = kwargs.get("telefono", self.telefono)
        obra_social = kwargs.get("obra_social", self.obra_social)

        errors = self.validate(
            nombre, apellido, dni, email, usuario=self.usuario, telefono=telefono
        )
        if dni and Paciente.objects.filter(dni=str(dni).strip()).exclude(pk=self.pk).exists():
            errors.append("Ya existe otro paciente con ese DNI.")

        if errors:
            return errors

        self.nombre = str(nombre).strip()
        self.apellido = str(apellido).strip()
        self.dni = str(dni).strip()
        self.email = str(email).strip()
        self.telefono = str(telefono).strip() if telefono else ""
        self.obra_social = obra_social
        self.save()
        return []
       
class FranjaHoraria(models.Model):
    class DiaSemana(models.IntegerChoices):
        LUNES = 0, "Lunes"
        MARTES = 1, "Martes"
        MIERCOLES = 2, "Miércoles"
        JUEVES = 3, "Jueves"
        VIERNES = 4, "Viernes"
        SABADO = 5, "Sábado"
        DOMINGO = 6, "Domingo"

    medico = models.ForeignKey(
        Medico,
        on_delete=models.CASCADE,
        related_name="franjas",
    )
    dia_semana = models.IntegerField(choices=DiaSemana.choices)
    hora_inicio = models.TimeField()
    hora_fin = models.TimeField()

    class Meta:
        verbose_name = "Franja Horaria"
        verbose_name_plural = "Franjas Horarias"
        ordering = ["dia_semana", "hora_inicio"]

    def __str__(self):
        return f"{self.medico.apellido} - {self.get_dia_semana_display()} ({self.hora_inicio:%H:%M} a {self.hora_fin:%H:%M})"

    @classmethod
    def validate(cls, medico, dia_semana: int, hora_inicio, hora_fin) -> list[str]:
        errors = []
        if medico is None:
            errors.append("El médico es obligatorio.")
        if dia_semana not in [choice[0] for choice in cls.DiaSemana.choices]:
            errors.append("El día de la semana seleccionado no es válido.")
        if not hora_inicio or not hora_fin:
            errors.append("Las horas de inicio y fin son obligatorias.")
        elif hora_fin <= hora_inicio:
            errors.append("La hora de fin debe ser posterior a la hora de inicio.")
        return errors

    @classmethod
    def new(cls, medico: Medico, dia_semana: int, hora_inicio, hora_fin):
        errors = cls.validate(medico, dia_semana, hora_inicio, hora_fin)
        if medico and hora_inicio and hora_fin and hora_fin > hora_inicio:
            solapada = cls.objects.filter(
                medico=medico,
                dia_semana=dia_semana,
                hora_inicio__lt=hora_fin,
                hora_fin__gt=hora_inicio,
            ).exists()
            if solapada:
                errors.append("La franja horaria se superpone con otra existente para ese día.")

        if errors:
            return None, errors

        instancia = cls.objects.create(
            medico=medico,
            dia_semana=dia_semana,
            hora_inicio=hora_inicio,
            hora_fin=hora_fin,
        )
        return instancia, []

    def update(self, **kwargs) -> list[str]:
        medico = kwargs.get("medico", self.medico)
        dia_semana = kwargs.get("dia_semana", self.dia_semana)
        hora_inicio = kwargs.get("hora_inicio", self.hora_inicio)
        hora_fin = kwargs.get("hora_fin", self.hora_fin)

        errors = self.validate(medico, dia_semana, hora_inicio, hora_fin)
        if medico and hora_inicio and hora_fin and hora_fin > hora_inicio:
            solapada = (
                FranjaHoraria.objects.filter(
                    medico=medico,
                    dia_semana=dia_semana,
                    hora_inicio__lt=hora_fin,
                    hora_fin__gt=hora_inicio,
                )
                .exclude(pk=self.pk)
                .exists()
            )
            if solapada:
                errors.append("La franja horaria se superpone con otra existente para ese día.")

        if errors:
            return errors

        self.medico = medico
        self.dia_semana = dia_semana
        self.hora_inicio = hora_inicio
        self.hora_fin = hora_fin
        self.save()
        return []

class Ausencia(models.Model):
    medico = models.ForeignKey(
        Medico,
        on_delete=models.CASCADE,
        related_name="ausencias",
    )
    motivo = models.CharField(max_length=255)
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()

    class Meta:
        verbose_name = "Ausencia"
        verbose_name_plural = "Ausencias"
        ordering = ["-fecha_inicio"]

    def __str__(self):
        return f"Ausencia Dr./Dra. {self.medico.apellido}: {self.fecha_inicio} al {self.fecha_fin}"

    @classmethod
    def validate(cls, medico, motivo: str, fecha_inicio, fecha_fin) -> list[str]:
        errors = []
        if medico is None:
            errors.append("El médico es obligatorio.")
        if not motivo or not str(motivo).strip():
            errors.append("El motivo de la ausencia es obligatorio.")
        if not fecha_inicio or not fecha_fin:
            errors.append("Las fechas de inicio y fin son obligatorias.")
        elif fecha_fin < fecha_inicio:
            errors.append("La fecha de fin no puede ser anterior a la fecha de inicio.")
        return errors

    def reprogramar_turnos_afectados(self) -> int:
        """Opcional 3: Busca turnos activos en el rango de ausencia, propone una nueva
        fecha disponible en la siguiente franja libre del médico y crea un Recordatorio
        pidiendo confirmación al paciente.
        """
        turnos_afectados = Turno.objects.filter(
            medico=self.medico,
            fecha_hora__date__gte=self.fecha_inicio,
            fecha_hora__date__lte=self.fecha_fin,
            estado__in=[Turno.Estado.PENDIENTE, Turno.Estado.CONFIRMADO],
        ).order_by("fecha_hora")

        reprogramados = 0
        for turno in turnos_afectados:
            nueva_fecha = self._buscar_siguiente_slot_disponible(turno.fecha_hora)
            if nueva_fecha:
                fecha_anterior_str = timezone.localtime(turno.fecha_hora).strftime("%d/%m/%Y %H:%M")
                nueva_fecha_str = timezone.localtime(nueva_fecha).strftime("%d/%m/%Y %H:%M")

                turno.fecha_hora = nueva_fecha
                turno.estado = Turno.Estado.REPROGRAMADO_PENDIENTE
                turno.save()

                Recordatorio.new(
                    usuario=turno.paciente.usuario,
                    turno=turno,
                    tipo=Recordatorio.Tipo.REPROGRAMACION,
                    asunto="Turno reprogramado por ausencia médica",
                    mensaje=(
                        f"El Dr./Dra. {self.medico.nombre_completo()} estará ausente ({self.motivo}). "
                        f"Su turno del {fecha_anterior_str} fue reprogramado para el {nueva_fecha_str}. "
                        f"Por favor confirme o cancele el nuevo horario desde su panel."
                    ),
                )
                reprogramados += 1
        return reprogramados

    def _buscar_siguiente_slot_disponible(self, fecha_original):
        """Busca el próximo hueco de 30 minutos posterior a fecha_fin que respete
        franjas horarias, otras ausencias y turnos ya ocupados.
        """
        dia_busqueda = self.fecha_fin + timedelta(days=1)
        hora_base = fecha_original.time()

        for offset in range(1, 61):  # Busca hasta 60 días hacia adelante
            candidato_dia = dia_busqueda + timedelta(days=offset - 1)
            if self.medico.esta_ausente_en(candidato_dia):
                continue

            franjas_dia = self.medico.franjas.filter(dia_semana=candidato_dia.weekday())
            if franjas_dia.exists():
                for franja in franjas_dia:
                    cursor = timezone.make_aware(
                        timezone.datetime.combine(candidato_dia, franja.hora_inicio)
                    )
                    limite = timezone.make_aware(
                        timezone.datetime.combine(candidato_dia, franja.hora_fin)
                    )
                    while cursor < limite:
                        if not Turno.hay_superposicion(self.medico, cursor):
                            return cursor
                        cursor += timedelta(minutes=30)
            else:
                candidato = timezone.make_aware(
                    timezone.datetime.combine(candidato_dia, hora_base)
                )
                if not Turno.hay_superposicion(self.medico, candidato):
                    return candidato
        return None

    @classmethod
    def new(cls, medico: Medico, motivo: str, fecha_inicio, fecha_fin):
        errors = cls.validate(medico, motivo, fecha_inicio, fecha_fin)
        if medico and fecha_inicio and fecha_fin and fecha_fin >= fecha_inicio:
            solapada = cls.objects.filter(
                medico=medico,
                fecha_inicio__lte=fecha_fin,
                fecha_fin__gte=fecha_inicio,
            ).exists()
            if solapada:
                errors.append("Ya existe una ausencia registrada que se superpone con esas fechas.")

        if errors:
            return None, errors

        instancia = cls.objects.create(
            medico=medico,
            motivo=str(motivo).strip(),
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
        )
        instancia.reprogramar_turnos_afectados()
        return instancia, []

    def update(self, **kwargs) -> list[str]:
        medico = kwargs.get("medico", self.medico)
        motivo = kwargs.get("motivo", self.motivo)
        fecha_inicio = kwargs.get("fecha_inicio", self.fecha_inicio)
        fecha_fin = kwargs.get("fecha_fin", self.fecha_fin)

        errors = self.validate(medico, motivo, fecha_inicio, fecha_fin)
        if medico and fecha_inicio and fecha_fin and fecha_fin >= fecha_inicio:
            solapada = (
                Ausencia.objects.filter(
                    medico=medico,
                    fecha_inicio__lte=fecha_fin,
                    fecha_fin__gte=fecha_inicio,
                )
                .exclude(pk=self.pk)
                .exists()
            )
            if solapada:
                errors.append("Ya existe otra ausencia registrada en esas fechas.")

        if errors:
            return errors

        self.medico = medico
        self.motivo = str(motivo).strip()
        self.fecha_inicio = fecha_inicio
        self.fecha_fin = fecha_fin
        self.save()
        self.reprogramar_turnos_afectados()
        return []

class Turno(models.Model):
    DURACION_MINUTOS = 30

    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        CONFIRMADO = "confirmado", "Confirmado"
        CANCELADO = "cancelado", "Cancelado"
        REPROGRAMADO_PENDIENTE = "reprogramado_pendiente", "Reprogramado (Pendiente de confirmación)"

    medico = models.ForeignKey(
        Medico,
        on_delete=models.CASCADE,
        related_name="turnos",
    )
    paciente = models.ForeignKey(
        Paciente,
        on_delete=models.CASCADE,
        related_name="turnos",
    )
    fecha_hora = models.DateTimeField()
    motivo = models.TextField()
    estado = models.CharField(
        max_length=30,
        choices=Estado.choices,
        default=Estado.PENDIENTE,
    )
    observaciones = models.TextField(
        blank=True,
        default="",
        help_text="Notas clínicas u observaciones cargadas por el médico en el historial.",
    )
    creado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="turnos_creados",
    )

    class Meta:
        verbose_name = "Turno"
        verbose_name_plural = "Turnos"
        ordering = ["fecha_hora"]

    def __str__(self):
        fecha_str = timezone.localtime(self.fecha_hora).strftime("%d/%m/%Y %H:%M")
        return f"Turno {fecha_str} - {self.paciente.apellido} con Dr./Dra. {self.medico.apellido}"

    def esta_pendiente(self) -> bool:
        return self.estado in [self.Estado.PENDIENTE, self.Estado.REPROGRAMADO_PENDIENTE]

    def confirmar(self) -> bool:
        if self.estado == self.Estado.CANCELADO:
            return False
        self.estado = self.Estado.CONFIRMADO
        self.save()
        Recordatorio.new(
            usuario=self.paciente.usuario,
            turno=self,
            tipo=Recordatorio.Tipo.CONFIRMACION,
            asunto="Turno confirmado",
            mensaje=(
                f"Su turno con el Dr./Dra. {self.medico.nombre_completo()} "
                f"para el {timezone.localtime(self.fecha_hora).strftime('%d/%m/%Y %H:%M')} ha sido confirmado."
            ),
        )
        return True

    def cancelar(self) -> bool:
        if self.estado == self.Estado.CANCELADO:
            return False
        self.estado = self.Estado.CANCELADO
        self.save()
        return True

    @classmethod
    def hay_superposicion(cls, medico: Medico, fecha_hora, exclude_pk=None) -> bool:
        """Verifica si existe otro turno activo para el médico dentro de la ventana de 30 min."""
        inicio = fecha_hora - timedelta(minutes=cls.DURACION_MINUTOS - 1)
        fin = fecha_hora + timedelta(minutes=cls.DURACION_MINUTOS - 1)
        qs = cls.objects.filter(
            medico=medico,
            fecha_hora__range=(inicio, fin),
        ).exclude(estado=cls.Estado.CANCELADO)
        if exclude_pk is not None:
            qs = qs.exclude(pk=exclude_pk)
        return qs.exists()

    @classmethod
    def validate(
        cls,
        medico,
        paciente,
        fecha_hora,
        motivo: str,
        estado: str = Estado.PENDIENTE,
        validar_futuro: bool = True,
    ) -> list[str]:
        errors = []
        if medico is None:
            errors.append("Debe seleccionar un médico.")
        if paciente is None:
            errors.append("Debe seleccionar un paciente.")
        if fecha_hora is None:
            errors.append("La fecha y hora del turno son obligatorias.")
        elif validar_futuro and fecha_hora <= timezone.now():
            errors.append("La fecha y hora del turno deben ser futuras.")
        if not motivo or not str(motivo).strip():
            errors.append("El motivo de la consulta es obligatorio.")
        if estado not in [choice[0] for choice in cls.Estado.choices]:
            errors.append("El estado del turno no es válido.")
        return errors

    @classmethod
    def new(
        cls,
        medico: Medico,
        paciente: Paciente,
        fecha_hora,
        motivo: str,
        creado_por=None,
        estado: str = Estado.PENDIENTE,
        observaciones: str = "",
    ):
        errors = cls.validate(medico, paciente, fecha_hora, motivo, estado=estado, validar_futuro=True)
        if medico and fecha_hora:
            if medico.esta_ausente_en(fecha_hora):
                errors.append("El médico se encuentra ausente en la fecha seleccionada.")
            if not medico.atiende_en_franja(fecha_hora):
                errors.append("El horario seleccionado está fuera de las franjas de atención del médico.")
            if cls.hay_superposicion(medico, fecha_hora):
                errors.append("El médico ya tiene otro turno asignado en ese horario.")

        if errors:
            return None, errors

        instancia = cls.objects.create(
            medico=medico,
            paciente=paciente,
            fecha_hora=fecha_hora,
            motivo=str(motivo).strip(),
            estado=estado,
            observaciones=str(observaciones).strip() if observaciones else "",
            creado_por=creado_por,
        )

        # Crear recordatorio inicial al paciente
        if paciente.usuario:
            Recordatorio.new(
                usuario=paciente.usuario,
                turno=instancia,
                tipo=Recordatorio.Tipo.RECORDATORIO,
                asunto="Nuevo turno solicitado",
                mensaje=(
                    f"Solicitaste un con Dr./Dra. {medico.nombre_completo()} "
                    f"({medico.especialidad.nombre}) para el "
                    f"{timezone.localtime(fecha_hora).strftime('%d/%m/%Y %H:%M')}."
                ),
            )
        return instancia, []

    def update(self, **kwargs) -> list[str]:
        medico = kwargs.get("medico", self.medico)
        paciente = kwargs.get("paciente", self.paciente)
        fecha_hora = kwargs.get("fecha_hora", self.fecha_hora)
        motivo = kwargs.get("motivo", self.motivo)
        estado = kwargs.get("estado", self.estado)
        observaciones = kwargs.get("observaciones", self.observaciones)

        # Solo exigimos fecha futura si se está modificando la fecha/hora del turno
        cambio_fecha = "fecha_hora" in kwargs and kwargs["fecha_hora"] != self.fecha_hora
        cambio_medico = "medico" in kwargs and kwargs["medico"] != self.medico
        reactivando = self.estado == self.Estado.CANCELADO and estado != self.Estado.CANCELADO

        errors = self.validate(
            medico, paciente, fecha_hora, motivo, estado=estado, validar_futuro=cambio_fecha
        )

        if (cambio_fecha or cambio_medico or reactivando) and medico and fecha_hora and estado != self.Estado.CANCELADO:
            if medico.esta_ausente_en(fecha_hora):
                errors.append("El médico se encuentra ausente en la fecha seleccionada.")
            if not medico.atiende_en_franja(fecha_hora):
                errors.append("El horario seleccionado está fuera de las franjas de atención del médico.")
            if self.hay_superposicion(medico, fecha_hora, exclude_pk=self.pk):
                errors.append("El médico ya tiene otro turno asignado en ese horario.")

        if errors:
            return errors

        self.medico = medico
        self.paciente = paciente
        self.fecha_hora = fecha_hora
        self.motivo = str(motivo).strip()
        self.estado = estado
        self.observaciones = str(observaciones).strip() if observaciones else ""
        self.save()
        return []


class Recordatorio(models.Model):
    class Tipo(models.TextChoices):
        RECORDATORIO = "recordatorio", "Recordatorio de turno"
        CONFIRMACION = "confirmacion", "Confirmación de turno"
        REPROGRAMACION = "reprogramacion", "Reprogramación por ausencia"
        SISTEMA = "sistema", "Aviso del sistema"

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="recordatorios",
    )
    turno = models.ForeignKey(
        Turno,
        on_delete=models.CASCADE,
        related_name="recordatorios",
        null=True,
        blank=True,
    )
    fecha_envio = models.DateTimeField(auto_now_add=True)
    tipo = models.CharField(
        max_length=25,
        choices=Tipo.choices,
        default=Tipo.RECORDATORIO,
    )
    asunto = models.CharField(max_length=150)
    mensaje = models.TextField()
    leido = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Recordatorio"
        verbose_name_plural = "Recordatorios"
        ordering = ["-fecha_envio"]

    def __str__(self):
        estado_leido = "Leído" if self.leido else "No leído"
        return f"[{estado_leido}] {self.asunto} -> {self.usuario.username}"

    def marcar_como_leido(self):
        if not self.leido:
            self.leido = True
            self.save()

    @classmethod
    def validate(cls, usuario, asunto: str, mensaje: str, tipo: str = Tipo.RECORDATORIO) -> list[str]:
        errors = []
        if usuario is None:
            errors.append("El usuario destinatario es obligatorio.")
        if not asunto or not str(asunto).strip():
            errors.append("El asunto del recordatorio es obligatorio.")
        if not mensaje or not str(mensaje).strip():
            errors.append("El mensaje del recordatorio es obligatorio.")
        if tipo not in [choice[0] for choice in cls.Tipo.choices]:
            errors.append("El tipo de recordatorio no es válido.")
        return errors

    @classmethod
    def new(
        cls,
        usuario,
        asunto: str,
        mensaje: str,
        tipo: str = Tipo.RECORDATORIO,
        turno: Turno | None = None,
    ):
        errors = cls.validate(usuario, asunto, mensaje, tipo=tipo)
        if errors:
            return None, errors

        instancia = cls.objects.create(
            usuario=usuario,
            turno=turno,
            tipo=tipo,
            asunto=str(asunto).strip(),
            mensaje=str(mensaje).strip(),
        )
        return instancia, []

    def update(self, **kwargs) -> list[str]:
        asunto = kwargs.get("asunto", self.asunto)
        mensaje = kwargs.get("mensaje", self.mensaje)
        tipo = kwargs.get("tipo", self.tipo)
        leido = kwargs.get("leido", self.leido)

        errors = self.validate(self.usuario, asunto, mensaje, tipo=tipo)
        if errors:
            return errors

        self.asunto = str(asunto).strip()
        self.mensaje = str(mensaje).strip()
        self.tipo = tipo
        self.leido = bool(leido)
        self.save()
        return []