from django.contrib.auth.models import User
from django.test import TestCase

from accounts.models import SolicitudMedico
from app.models import Especialidad, Medico


class SolicitudMedicoModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="doc_candidato", password="Password123!")
        self.especialidad, _ = Especialidad.new("Neurología")

    def test_validate_solicitud_medico_datos_validos_e_invalidos(self):
        self.assertEqual(
            SolicitudMedico.validate(self.user, "Elena", "Gómez", "MP-7788", self.especialidad),
            [],
        )
        self.assertTrue(
            len(SolicitudMedico.validate(None, "Elena", "Gómez", "MP-7788", self.especialidad)) > 0
        )
        self.assertTrue(
            len(SolicitudMedico.validate(self.user, "", "Gómez", "MP-7788", self.especialidad)) > 0
        )
        self.assertTrue(
            len(SolicitudMedico.validate(self.user, "Elena", "Gómez", "", self.especialidad)) > 0
        )
        self.assertTrue(
            len(SolicitudMedico.validate(self.user, "Elena", "Gómez", "MP-7788", None)) > 0
        )

    def test_new_solicitud_medico_valida_y_duplicada(self):
        solicitud, errores = SolicitudMedico.new(
            usuario=self.user,
            nombre="Elena",
            apellido="Gómez",
            matricula="MP-7788",
            especialidad=self.especialidad,
        )
        self.assertEqual(errores, [])
        self.assertEqual(solicitud.estado, SolicitudMedico.Estado.PENDIENTE)

        dup, errores_dup = SolicitudMedico.new(
            usuario=self.user,
            nombre="Elena",
            apellido="Gómez",
            matricula="MP-7788",
            especialidad=self.especialidad,
        )
        self.assertIsNone(dup)
        self.assertTrue(len(errores_dup) > 0)

    def test_update_solicitud_medico_y_aprobacion(self):
        solicitud, _ = SolicitudMedico.new(
            usuario=self.user,
            nombre="Elena",
            apellido="Gómez",
            matricula="MP-7788",
            especialidad=self.especialidad,
        )
        errores_upd = solicitud.update(nombre="Elena María")
        self.assertEqual(errores_upd, [])
        solicitud.refresh_from_db()
        self.assertEqual(solicitud.nombre, "Elena María")

        medico, errores_ap = solicitud.aprobar()
        self.assertEqual(errores_ap, [])
        self.assertIsNotNone(medico)
        self.assertEqual(medico.usuario, self.user)
        self.assertTrue(self.user.groups.filter(name="Medicos").exists())

        # Rechazar una solicitud ya aprobada retorna False
        self.assertFalse(solicitud.rechazar())