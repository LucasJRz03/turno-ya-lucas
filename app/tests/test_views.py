from datetime import time, timedelta
from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from app.models import (
    Ausencia,
    Especialidad,
    FranjaHoraria,
    Medico,
    ObraSocial,
    Paciente,
    Recordatorio,
    Turno,
)


class BaseViewsTestCase(TestCase):
    """Configuración base con roles (Admin, Médico, Paciente) y datos clínicos."""

    def setUp(self):
        self.grupo_pacientes, _ = Group.objects.get_or_create(name="Pacientes")
        self.grupo_medicos, _ = Group.objects.get_or_create(name="Medicos")
        self.grupo_admin, _ = Group.objects.get_or_create(name="Administradores")

        # Usuarios
        self.admin_user = User.objects.create_superuser(
            username="admin_test",
            email="admin@test.com",
            password="Password123!",
        )
        self.admin_user.groups.add(self.grupo_admin)

        self.medico_user = User.objects.create_user(
            username="dr_test",
            email="dr@test.com",
            password="Password123!",
        )
        self.medico_user.groups.add(self.grupo_medicos)

        self.otro_medico_user = User.objects.create_user(
            username="dra_otra",
            email="dra@test.com",
            password="Password123!",
        )
        self.otro_medico_user.groups.add(self.grupo_medicos)

        self.paciente_user = User.objects.create_user(
            username="pac_test",
            email="pac@test.com",
            password="Password123!",
        )
        self.paciente_user.groups.add(self.grupo_pacientes)

        self.otro_paciente_user = User.objects.create_user(
            username="pac_otro",
            email="otro@test.com",
            password="Password123!",
        )
        self.otro_paciente_user.groups.add(self.grupo_pacientes)

        # Catálogo clínico
        self.esp_cardio, _ = Especialidad.new("Cardiología", "Corazón")
        self.esp_pedia, _ = Especialidad.new("Pediatría", "Niños")
        self.osde, _ = ObraSocial.new("OSDE", requiere_token=True)

        # Perfiles
        self.medico, _ = Medico.new(
            nombre="Juan",
            apellido="Pérez",
            matricula="MP-5001",
            especialidad=self.esp_cardio,
            usuario=self.medico_user,
            obras_sociales=[self.osde],
        )
        self.otro_medico, _ = Medico.new(
            nombre="María",
            apellido="González",
            matricula="MP-5002",
            especialidad=self.esp_pedia,
            usuario=self.otro_medico_user,
        )

        self.paciente, _ = Paciente.new(
            usuario=self.paciente_user,
            nombre="Pepe",
            apellido="Argento",
            dni="30111222",
            email="pac@test.com",
            obra_social=self.osde,
        )
        self.otro_paciente, _ = Paciente.new(
            usuario=self.otro_paciente_user,
            nombre="Ana",
            apellido="Martínez",
            dni="32999888",
            email="otro@test.com",
        )

        # Fecha futura hábil (próximo lunes a las 10:00)
        hoy = timezone.localdate()
        dias_hasta_lunes = (7 - hoy.weekday()) % 7 or 7
        self.proximo_lunes = hoy + timedelta(days=dias_hasta_lunes)
        self.fecha_turno_valida = timezone.make_aware(
            timezone.datetime.combine(self.proximo_lunes, time(10, 0))
        )

        # Franja horaria los lunes de 09:00 a 13:00 para self.medico
        self.franja, _ = FranjaHoraria.new(
            medico=self.medico,
            dia_semana=0,  # Lunes
            hora_inicio=time(9, 0),
            hora_fin=time(13, 0),
        )


class ProteccionAccesoViewsTest(BaseViewsTestCase):
    """Verifica LoginRequiredMixin y permisos diferenciados por rol en todas las vistas."""

    def test_usuario_anonimo_redirige_a_login(self):
        rutas_protegidas = [
            reverse("app:home"),
            reverse("app:lista_medicos"),
            reverse("app:lista_turnos"),
            reverse("app:nuevo_turno"),
            reverse("app:lista_pacientes"),
            reverse("app:gestion_ausencias"),
            reverse("app:gestion_franjas"),
            reverse("app:recordatorios"),
        ]
        for url in rutas_protegidas:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302)
            self.assertIn("/accounts/login/", response.url)

    def test_paciente_no_puede_acceder_a_vistas_de_medico_o_staff(self):
        self.client.force_login(self.paciente_user)
        rutas_restringidas = [
            reverse("app:lista_pacientes"),
            reverse("app:gestion_ausencias"),
            reverse("app:gestion_franjas"),
        ]
        for url in rutas_restringidas:
            response = self.client.get(url)
            self.assertIn(response.status_code, [302, 403])

    def test_medico_no_puede_sacar_turno_como_paciente(self):
        self.client.force_login(self.medico_user)
        response = self.client.get(reverse("app:nuevo_turno"))
        self.assertIn(response.status_code, [302, 403])


class HomeYMedicosViewsTest(BaseViewsTestCase):
    """Tests del panel principal (con aislamiento de datos) y catálogo de médicos."""

    def test_home_paciente_filtra_solo_sus_turnos(self):
        hoy_tarde = timezone.now() + timedelta(hours=1)
        Turno.objects.create(
            medico=self.otro_medico,
            paciente=self.otro_paciente,
            fecha_hora=hoy_tarde,
            motivo="Consulta ajena",
            estado=Turno.Estado.PENDIENTE,
        )

        self.client.force_login(self.paciente_user)
        response = self.client.get(reverse("app:home"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["turnos_hoy"], 0)
        self.assertEqual(response.context["turnos_pendientes_count"], 0)
        self.assertEqual(len(response.context["proximos_turnos"]), 0)

    def test_lista_medicos_filtra_por_especialidad_y_busqueda(self):
        self.client.force_login(self.paciente_user)
        url = reverse("app:lista_medicos")

        resp_filtro = self.client.get(url, {"especialidad": self.esp_cardio.pk})
        self.assertEqual(resp_filtro.status_code, 200)
        self.assertIn(self.medico, resp_filtro.context["medicos"])
        self.assertNotIn(self.otro_medico, resp_filtro.context["medicos"])

        resp_q = self.client.get(url, {"q": "González"})
        self.assertIn(self.otro_medico, resp_q.context["medicos"])
        self.assertNotIn(self.medico, resp_q.context["medicos"])

    def test_detalle_medico_muestra_obras_sociales_y_franjas(self):
        self.client.force_login(self.paciente_user)
        response = self.client.get(reverse("app:detalle_medico", args=[self.medico.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Pérez")
        self.assertContains(response, "OSDE")


class GestionTurnosViewsTest(BaseViewsTestCase):
    """Tests de creación, listado, confirmación, cancelación y control IDOR de turnos."""

    def test_paciente_crea_turno_valido_y_genera_recordatorio(self):
        self.client.force_login(self.paciente_user)
        data = {
            "medico": self.medico.pk,
            "fecha_hora": self.fecha_turno_valida.strftime("%Y-%m-%dT%H:%M"),
            "motivo": "Control cardiológico anual",
        }
        response = self.client.post(reverse("app:nuevo_turno"), data=data)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Turno.objects.count(), 1)
        turno = Turno.objects.first()
        self.assertEqual(turno.paciente, self.paciente)
        self.assertEqual(turno.estado, Turno.Estado.PENDIENTE)
        self.assertEqual(Recordatorio.objects.filter(usuario=self.paciente_user).count(), 1)

    def test_paciente_no_puede_crear_turno_fuera_de_franja(self):
        self.client.force_login(self.paciente_user)
        martes = self.proximo_lunes + timedelta(days=1)
        fecha_invalida = timezone.make_aware(timezone.datetime.combine(martes, time(10, 0)))

        response = self.client.post(
            reverse("app:nuevo_turno"),
            data={
                "medico": self.medico.pk,
                "fecha_hora": fecha_invalida.strftime("%Y-%m-%dT%H:%M"),
                "motivo": "Consulta fuera de horario",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Turno.objects.count(), 0)
        self.assertTrue(response.context["form"].errors)

    def test_lista_turnos_aisla_turnos_por_usuario(self):
        turno_propio, _ = Turno.new(
            medico=self.medico,
            paciente=self.paciente,
            fecha_hora=self.fecha_turno_valida,
            motivo="Mi consulta",
        )
        turno_ajeno, _ = Turno.new(
            medico=self.otro_medico,
            paciente=self.otro_paciente,
            fecha_hora=self.fecha_turno_valida,
            motivo="Consulta de Ana",
        )

        self.client.force_login(self.paciente_user)
        response = self.client.get(reverse("app:lista_turnos"))
        turnos_visibles = list(response.context["turnos"])
        self.assertIn(turno_propio, turnos_visibles)
        self.assertNotIn(turno_ajeno, turnos_visibles)

    def test_medico_confirma_turno_pendiente_de_su_agenda(self):
        turno, _ = Turno.new(
            medico=self.medico,
            paciente=self.paciente,
            fecha_hora=self.fecha_turno_valida,
            motivo="Chequeo",
        )
        self.client.force_login(self.medico_user)
        response = self.client.post(reverse("app:confirmar_turno", args=[turno.pk]))
        self.assertEqual(response.status_code, 302)
        turno.refresh_from_db()
        self.assertEqual(turno.estado, Turno.Estado.CONFIRMADO)

    def test_paciente_no_puede_cancelar_turno_ajeno_idor(self):
        turno_ajeno, _ = Turno.new(
            medico=self.otro_medico,
            paciente=self.otro_paciente,
            fecha_hora=self.fecha_turno_valida,
            motivo="Turno privado de Ana",
        )
        self.client.force_login(self.paciente_user)
        response = self.client.post(reverse("app:cancelar_turno", args=[turno_ajeno.pk]))
        self.assertIn(response.status_code, [302, 404])
        turno_ajeno.refresh_from_db()
        self.assertEqual(turno_ajeno.estado, Turno.Estado.PENDIENTE)

    def test_get_a_cancelar_turno_no_cancela_y_redirige(self):
        turno, _ = Turno.new(
            medico=self.medico,
            paciente=self.paciente,
            fecha_hora=self.fecha_turno_valida,
            motivo="Chequeo",
        )
        self.client.force_login(self.paciente_user)
        response = self.client.get(reverse("app:cancelar_turno", args=[turno.pk]))
        self.assertEqual(response.status_code, 302)
        turno.refresh_from_db()
        self.assertEqual(turno.estado, Turno.Estado.PENDIENTE)


class OpcionalesViewsTest(BaseViewsTestCase):
    """Tests de las 4 funcionalidades opcionales: Franjas, Ausencias + Reprogramación,
    Historial médico con observaciones y Recordatorios."""

    def test_medico_crea_ausencia_y_reprograma_turno_afectado(self):
        FranjaHoraria.new(
            medico=self.medico,
            dia_semana=2,  # Miércoles
            hora_inicio=time(14, 0),
            hora_fin=time(18, 0),
        )
        turno, _ = Turno.new(
            medico=self.medico,
            paciente=self.paciente,
            fecha_hora=self.fecha_turno_valida,
            motivo="Control lunes",
        )

        self.client.force_login(self.medico_user)
        response = self.client.post(
            reverse("app:gestion_ausencias"),
            data={
                "motivo": "Congreso médico",
                "fecha_inicio": self.proximo_lunes.isoformat(),
                "fecha_fin": self.proximo_lunes.isoformat(),
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Ausencia.objects.filter(medico=self.medico).count(), 1)

        turno.refresh_from_db()
        self.assertEqual(turno.estado, Turno.Estado.REPROGRAMADO_PENDIENTE)
        self.assertGreater(turno.fecha_hora, self.fecha_turno_valida)

    def test_medico_carga_observacion_en_historial_clinico(self):
        turno, _ = Turno.new(
            medico=self.medico,
            paciente=self.paciente,
            fecha_hora=self.fecha_turno_valida,
            motivo="Consulta cardiológica",
        )
        self.client.force_login(self.medico_user)
        url = reverse("app:turno_observaciones", args=[turno.pk])
        response = self.client.post(
            url,
            data={"observaciones": "Electrocardiograma sin alteraciones. Control en 6 meses."},
        )
        self.assertEqual(response.status_code, 302)
        turno.refresh_from_db()
        self.assertIn("Electrocardiograma sin alteraciones", turno.observaciones)

    def test_paciente_marca_recordatorio_como_leido(self):
        rec, _ = Recordatorio.new(
            usuario=self.paciente_user,
            asunto="Recordatorio de prueba",
            mensaje="Mensaje de prueba",
        )
        self.assertFalse(rec.leido)

        self.client.force_login(self.paciente_user)
        response = self.client.post(reverse("app:recordatorio_leido", args=[rec.pk]))
        self.assertEqual(response.status_code, 302)
        rec.refresh_from_db()
        self.assertTrue(rec.leido)