"""Pruebas unitarias del modelo Medico."""

from datetime import datetime, time, timedelta
from django.contrib.auth.models import User
from django.db.models import ProtectedError
from django.test import TestCase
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

class EspecialidadModelTest(TestCase):
    def test_validate_especialidad_datos_validos(self):
        errores = Especialidad.validate("Cardiología", "Enfermedades del corazón")
        self.assertEqual(errores, [])

    def test_validate_especialidad_nombre_vacio_o_largo(self):
        self.assertTrue(len(Especialidad.validate("   ")) > 0)
        self.assertTrue(len(Especialidad.validate("A" * 101)) > 0)

    def test_new_especialidad_valida_y_duplicada(self):
        esp, errores = Especialidad.new("Pediatría", "Atención infantil")
        self.assertEqual(errores, [])
        self.assertIsNotNone(esp)
        self.assertEqual(str(esp), "Pediatría")

        duplicada, errores_dup = Especialidad.new("pediatría")
        self.assertIsNone(duplicada)
        self.assertTrue(len(errores_dup) > 0)

    def test_update_especialidad_sin_falso_positivo_y_con_error(self):
        esp1, _ = Especialidad.new("Neurología")
        esp2, _ = Especialidad.new("Oftalmología")

        errores_ok = esp1.update(nombre="Neurología", descripcion="Sistema nervioso")
        self.assertEqual(errores_ok, [])
        esp1.refresh_from_db()
        self.assertEqual(esp1.descripcion, "Sistema nervioso")

        errores_dup = esp1.update(nombre="Oftalmología")
        self.assertTrue(len(errores_dup) > 0)

class ObraSocialModelTest(TestCase):
    def test_validate_obra_social_datos_validos_e_invalidos(self):
        self.assertEqual(ObraSocial.validate("OSDE", "https://algo.com.ar", True), [])
        self.assertTrue(len(ObraSocial.validate("")) > 0)
        self.assertTrue(len(ObraSocial.validate("OSDE", requiere_token="si")) > 0)

    def test_new_obra_social_valida_y_duplicada(self):
        os, errores = ObraSocial.new("OSDE", "https://algo.com.ar", requiere_token=True)
        self.assertEqual(errores, [])
        self.assertTrue(os.requiere_token)

        os2, errores_dup = ObraSocial.new("osde")
        self.assertIsNone(os2)
        self.assertTrue(len(errores_dup) > 0)

    def test_update_obra_social_modifica_datos(self):
        os, _ = ObraSocial.new("Swiss Medical", requiere_token=True)
        errores = os.update(nombre="Swiss Medical", requiere_token=False)
        self.assertEqual(errores, [])
        os.refresh_from_db()
        self.assertFalse(os.requiere_token)

class MedicoModelTest(TestCase):
    """Verifica comportamiento básico y validaciones del modelo."""

    def setUp(self):
        self.especialidad, _ = Especialidad.new("Clínica Médica")
        self.otra_esp, _ = Especialidad.new("Dermatología")
        self.osde, _ = ObraSocial.new("OSDE")
        self.swiss, _ = ObraSocial.new("Swiss Medical")
        self.user_med = User.objects.create_user(username="dr_house", password="Password123!")

    def test_str_incluye_apellido_y_nombre(self):
        medico, _ = Medico.new("Laura", "Romero", "MP-1234", self.especialidad)
        self.assertIn("Romero", str(medico))
        self.assertIn("Laura", str(medico))

    def test_str_nombre_completo_y_cantidad_turnos(self):
        medico, _ = Medico.new("Juan", "Pérez", "MP-1001", self.especialidad)
        self.assertIn("Pérez", str(medico))
        self.assertIn("Juan", str(medico))
        self.assertEqual(medico.nombre_completo(), "Juan Pérez")
        self.assertEqual(medico.cantidad_turnos(), 0)

    def test_validate_datos_correctos_y_errores(self):
        self.assertEqual(Medico.validate("Ana", "Gómez", "MP-2002", self.especialidad), [])
        self.assertTrue(len(Medico.validate("", "Gómez", "MP-2002", self.especialidad)) > 0)
        self.assertTrue(len(Medico.validate("Ana", "", "MP-2002", self.especialidad)) > 0)
        self.assertTrue(len(Medico.validate("Ana", "Gómez", "", self.especialidad)) > 0)
        self.assertTrue(len(Medico.validate("Ana", "Gómez", "MP-2002", None)) > 0)

    def test_new_medico_valido_y_evita_duplicados(self):
        medico, errores = Medico.new(
            "Carlos",
            "Ruiz",
            "MP-3003",
            self.especialidad,
            usuario=self.user_med,
            obras_sociales=[self.osde]
        )
        self.assertEqual(errores, [])
        self.assertIsNotNone(medico)
        self.assertIn("Ruiz", str(medico))
        self.assertEqual(list(medico.obras_sociales.all()), [self.osde])

        # Matrícula duplicada
        dup, errores_dup = Medico.new(
            "Otro", 
            "Médico", 
            "MP-3003", 
            self.otra_esp
            )
        self.assertIsNone(dup)
        self.assertTrue(len(errores_dup) > 0)

        # Usuario duplicado
        dup_user, errores_user = Medico.new(
            "Otro", 
            "Médico", 
            "MP-3004", 
            self.otra_esp, 
            usuario=self.user_med
            )
        self.assertIsNone(dup_user)
        self.assertTrue(len(errores_user) > 0)

    def test_update_modifica_datos_y_maneja_errores(self):
        medico, _ = Medico.new(
            "Laura", "Díaz", "MP-4004", self.especialidad, obras_sociales=[self.osde]
            )
        errores = medico.update(
            nombre="Laura Beatriz",
            matricula="MP-4004",
            especialidad=self.otra_esp,
            obras_sociales=[self.osde, self.swiss],
        )
        self.assertEqual(errores, [])
        medico.refresh_from_db()
        self.assertEqual(medico.nombre, "Laura Beatriz")
        self.assertEqual(medico.especialidad, self.otra_esp)
        self.assertEqual(medico.obras_sociales.count(), 2)

        errores_inv = medico.update(matricula="")
        self.assertTrue(len(errores_inv) > 0)
        medico.refresh_from_db()
        self.assertEqual(medico.matricula, "MP-4004")

    def test_update_con_datos_invalidos_no_modifica(self):
        medico, _ = Medico.new("Laura", "Díaz", "MP-4005", self.especialidad)
        errors = medico.update(nombre="", apellido="", matricula="", especialidad=None)
        self.assertTrue(len(errors) > 0)
        medico.refresh_from_db()
        self.assertEqual(medico.nombre, "Laura")

    def test_proteccion_borrado_usuario_con_medico(self):
            user = User.objects.create_user(username="dr_protect", password="Password123!")
            Medico.new("Mario", "Bross", "MP-4099", self.especialidad, usuario=user)
            with self.assertRaises(ProtectedError):
                user.delete()

class PacienteModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="pac1", password="Password123!")
        self.user2 = User.objects.create_user(username="pac2", password="Password123!")
        self.obra_social, _ = ObraSocial.new("OSDE")

    def test_validate_paciente_datos_validos_e_invalidos(self):
        self.assertEqual(
            Paciente.validate("María", "López", "35123456", "maria@example.com", self.user, "+54 2901-555111"),
            [],
        )
        self.assertTrue(len(Paciente.validate("María", "López", "ABC1234", "maria@example.com", self.user)) > 0)
        self.assertTrue(len(Paciente.validate("María", "López", "123", "maria@example.com", self.user)) > 0)
        self.assertTrue(len(Paciente.validate("María", "López", "35123456", "sin-arroba", self.user)) > 0)
        self.assertTrue(len(Paciente.validate("María", "López", "35123456", "maria@example.com", None)) > 0)
        self.assertTrue(
            len(Paciente.validate("María", "López", "35123456", "maria@example.com", self.user, "tel-invalido")) > 0
        )

    def test_new_paciente_valido_y_dni_duplicado(self):
        pac, errores = Paciente.new(
            usuario=self.user,
            nombre="María",
            apellido="López",
            dni="35123456",
            email="maria@example.com",
            telefono="2901555111",
            obra_social=self.obra_social,
        )
        self.assertEqual(errores, [])
        self.assertEqual(pac.nombre_completo(), "María López")
        self.assertIn("35123456", str(pac))

        pac_dup, errores_dup = Paciente.new(
            self.user2, "Juan", "Gómez", "35123456", "juan@example.com"
        )
        self.assertIsNone(pac_dup)
        self.assertTrue(len(errores_dup) > 0)

    def test_update_paciente_sin_falso_positivo_dni(self):
        pac, _ = Paciente.new(self.user, "María", "López", "35123456", "maria@example.com")
        errores = pac.update(dni="35123456", telefono="2901999888")
        self.assertEqual(errores, [])
        pac.refresh_from_db()
        self.assertEqual(pac.telefono, "2901999888")


class FranjaHorariaModelTest(TestCase):
    def setUp(self):
        esp, _ = Especialidad.new("Traumatología")
        self.medico, _ = Medico.new("Diego", "Sosa", "MP-5005", esp)

    def test_validate_franja_horaria_valida_e_invalida(self):
        self.assertEqual(
            FranjaHoraria.validate(self.medico, FranjaHoraria.DiaSemana.LUNES, time(9, 0), time(13, 0)),
            [],
        )
        self.assertTrue(
            len(FranjaHoraria.validate(self.medico, FranjaHoraria.DiaSemana.MARTES, time(14, 0), time(10, 0))) > 0
        )
        self.assertTrue(
            len(FranjaHoraria.validate(self.medico, 99, time(9, 0), time(12, 0))) > 0
        )

    def test_new_franja_horaria_valida_y_solapada(self):
        franja, errores = FranjaHoraria.new(
            self.medico, FranjaHoraria.DiaSemana.LUNES, time(9, 0), time(13, 0)
        )
        self.assertEqual(errores, [])
        self.assertIsNotNone(franja)

        solapada, errores_sol = FranjaHoraria.new(
            self.medico, FranjaHoraria.DiaSemana.LUNES, time(12, 0), time(15, 0)
        )
        self.assertIsNone(solapada)
        self.assertTrue(len(errores_sol) > 0)

    def test_update_franja_horaria_sin_falso_positivo(self):
        franja, _ = FranjaHoraria.new(
            self.medico, FranjaHoraria.DiaSemana.MIERCOLES, time(8, 0), time(12, 0)
        )
        errores = franja.update(hora_fin=time(13, 0))
        self.assertEqual(errores, [])
        franja.refresh_from_db()
        self.assertEqual(franja.hora_fin, time(13, 0))


class AusenciaModelTest(TestCase):
    def setUp(self):
        esp, _ = Especialidad.new("Cardiología")
        self.user_med = User.objects.create_user(username="med_aus", password="Password123!")
        self.medico, _ = Medico.new("Roberto", "Favaloro", "MP-9999", esp, usuario=self.user_med)

        self.user_pac = User.objects.create_user(username="pac_aus", password="Password123!")
        self.paciente, _ = Paciente.new(
            self.user_pac, "Lucía", "Fernández", "38999888", "lucia@example.com"
        )

        hoy = timezone.localdate()
        dias_hasta_lunes = (7 - hoy.weekday()) % 7 or 7
        self.lunes_futuro = hoy + timedelta(days=dias_hasta_lunes)
        self.fecha_turno = timezone.make_aware(datetime.combine(self.lunes_futuro, time(10, 0)))

    def test_validate_ausencia_valida_e_invalida(self):
        self.assertEqual(
            Ausencia.validate(self.medico, "Vacaciones", self.lunes_futuro, self.lunes_futuro + timedelta(days=3)),
            [],
        )
        self.assertTrue(
            len(Ausencia.validate(self.medico, "Error fechas", self.lunes_futuro, self.lunes_futuro - timedelta(days=1)))
            > 0
        )
        self.assertTrue(
            len(Ausencia.validate(self.medico, "", self.lunes_futuro, self.lunes_futuro)) > 0
        )

    def test_new_ausencia_reprograma_turnos_y_evita_solapamiento(self):
        turno, _ = Turno.new(self.medico, self.paciente, self.fecha_turno, "Control")
        turno.confirmar()

        ausencia, errores = Ausencia.new(
            medico=self.medico,
            motivo="Congreso médico",
            fecha_inicio=self.lunes_futuro,
            fecha_fin=self.lunes_futuro,
        )
        self.assertEqual(errores, [])
        self.assertIsNotNone(ausencia)

        # Verifica reprogramación automática 
        turno.refresh_from_db()
        self.assertGreater(turno.fecha_hora.date(), self.lunes_futuro)
        self.assertEqual(turno.estado, Turno.Estado.REPROGRAMADO_PENDIENTE)

        # Ausencia solapada falla
        dup, errores_dup = Ausencia.new(
            self.medico, "Otra", self.lunes_futuro, self.lunes_futuro
        )
        self.assertIsNone(dup)
        self.assertTrue(len(errores_dup) > 0)

    def test_update_ausencia_modifica_motivo_sin_falso_positivo(self):
        ausencia, _ = Ausencia.new(
            self.medico, "Motivo inicial", self.lunes_futuro, self.lunes_futuro
        )
        errores = ausencia.update(motivo="Motivo actualizado")
        self.assertEqual(errores, [])
        ausencia.refresh_from_db()
        self.assertEqual(ausencia.motivo, "Motivo actualizado")


class TurnoModelTest(TestCase):
    def setUp(self):
        esp, _ = Especialidad.new("Clínica")
        self.medico, _ = Medico.new("Ana", "Pérez", "MP-7777", esp)
        self.user_pac = User.objects.create_user(username="pac_t", password="Password123!")
        self.paciente, _ = Paciente.new(self.user_pac, "Carlos", "Gómez", "30111222", "carlos@example.com")

        hoy = timezone.localdate()
        dias_hasta_lunes = (7 - hoy.weekday()) % 7 or 7
        self.lunes_futuro = hoy + timedelta(days=dias_hasta_lunes)
        self.fecha_turno = timezone.make_aware(datetime.combine(self.lunes_futuro, time(10, 0)))

    def test_validate_turno_valido_e_invalido(self):
        self.assertEqual(
            Turno.validate(self.medico, self.paciente, self.fecha_turno, "Control"),
            [],
        )
        pasado = timezone.now() - timedelta(hours=2)
        self.assertTrue(len(Turno.validate(self.medico, self.paciente, pasado, "Control")) > 0)
        self.assertTrue(len(Turno.validate(self.medico, self.paciente, self.fecha_turno, "")) > 0)

    def test_new_turno_valido_superpuesto_y_fuera_de_franja(self):
        turno, errores = Turno.new(self.medico, self.paciente, self.fecha_turno, "Chequeo")
        self.assertEqual(errores, [])
        self.assertTrue(turno.esta_pendiente())

        # Superposición en ventana de 30 min
        solapado, err_sol = Turno.new(
            self.medico, self.paciente, self.fecha_turno + timedelta(minutes=15), "Otro"
        )
        self.assertIsNone(solapado)
        self.assertTrue(len(err_sol) > 0)

        # Fuera de franja horaria
        FranjaHoraria.new(self.medico, FranjaHoraria.DiaSemana.LUNES, time(8, 0), time(11, 0))
        fuera, err_franja = Turno.new(
            self.medico,
            self.paciente,
            timezone.make_aware(datetime.combine(self.lunes_futuro, time(16, 0))),
            "Tarde",
        )
        self.assertIsNone(fuera)
        self.assertTrue(len(err_franja) > 0)

    def test_update_turno_observaciones_y_confirmacion(self):
        turno, _ = Turno.new(self.medico, self.paciente, self.fecha_turno, "Chequeo")
        self.assertTrue(turno.confirmar())

        # cargar observaciones clínicas en el historial
        errores = turno.update(observaciones="Presión arterial normal 120/80.")
        self.assertEqual(errores, [])
        turno.refresh_from_db()
        self.assertEqual(turno.observaciones, "Presión arterial normal 120/80.")

        self.assertTrue(turno.cancelar())
        self.assertFalse(turno.confirmar())


class RecordatorioModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="usr_rec", password="Password123!")

    def test_validate_recordatorio_valido_e_invalido(self):
        self.assertEqual(Recordatorio.validate(self.user, "Aviso", "Mensaje de prueba"), [])
        self.assertTrue(len(Recordatorio.validate(None, "Aviso", "Mensaje")) > 0)
        self.assertTrue(len(Recordatorio.validate(self.user, "", "Mensaje")) > 0)

    def test_new_recordatorio_crea_no_leido(self):
        rec, errores = Recordatorio.new(self.user, "Recordatorio", "Tenés turno mañana")
        self.assertEqual(errores, [])
        self.assertFalse(rec.leido)

    def test_update_recordatorio_marca_como_leido(self):
        rec, _ = Recordatorio.new(self.user, "Recordatorio", "Tenés turno mañana")
        errores = rec.update(leido=True)
        self.assertEqual(errores, [])
        rec.refresh_from_db()
        self.assertTrue(rec.leido)