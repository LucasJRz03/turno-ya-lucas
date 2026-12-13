from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse

from accounts.models import SolicitudMedico
from app.models import Especialidad, Medico, ObraSocial, Paciente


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

class AccountsAuthViewsTest(TestCase):
    def setUp(self):
        self.obra_social, _ = ObraSocial.new("OSDE")
        self.registro_url = reverse("accounts:registro")
        self.login_url = reverse("accounts:login")
        self.logout_url = reverse("accounts:logout")
        self.home_url = reverse("app:home")

    def test_registro_usuario_exitoso_crea_user_paciente_y_grupo(self):
        data = {
            "username": "nuevo_pac",
            "nombre": "Sofía",
            "apellido": "Martínez",
            "dni": "40123456",
            "email": "sofia@example.com",
            "telefono": "2901445566",
            "obra_social": self.obra_social.pk,
            "password1": "ClaveSegura2000!",
            "password2": "ClaveSegura2000!",
        }
        response = self.client.post(self.registro_url, data)
        self.assertRedirects(response, self.home_url)

        user = User.objects.get(username="nuevo_pac")
        self.assertTrue(hasattr(user, "paciente"))
        self.assertEqual(user.paciente.dni, "40123456")
        self.assertEqual(user.paciente.obra_social, self.obra_social)
        self.assertTrue(user.groups.filter(name="Pacientes").exists())
        self.assertIn("_auth_user_id", self.client.session)

    def test_registro_usuario_dni_invalido_o_duplicado_no_crea_cuenta(self):
        user_existente = User.objects.create_user(username="existente", password="Password123!")
        Paciente.new(user_existente, "Juan", "Pérez", "35111222", "juan@example.com")

        data = {
            "username": "otro_usr",
            "nombre": "Ana",
            "apellido": "Gómez",
            "dni": "35111222",
            "email": "ana@example.com",
            "password1": "ClaveSegura2000!",
            "password2": "ClaveSegura2000!",
        }
        response = self.client.post(self.registro_url, data)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="otro_usr").exists())

    def test_login_y_logout_funcionan_correctamente(self):
        User.objects.create_user(username="login_ok", password="Password123!")

        # Credenciales incorrectas
        resp_fail = self.client.post(
            self.login_url, {"username": "login_ok", "password": "incorrecta"}
        )
        self.assertEqual(resp_fail.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

        # Credenciales correctas
        resp_ok = self.client.post(
            self.login_url, {"username": "login_ok", "password": "Password123!"}
        )
        self.assertRedirects(resp_ok, self.home_url)
        self.assertIn("_auth_user_id", self.client.session)

        # Logout por POST
        resp_out = self.client.post(self.logout_url)
        self.assertRedirects(resp_out, self.login_url)
        self.assertNotIn("_auth_user_id", self.client.session)


class AccountsPerfilYSolicitudViewsTest(TestCase):
    def setUp(self):
        self.especialidad, _ = Especialidad.new("Cardiología")
        self.user = User.objects.create_user(
            username="pac_perfil",
            first_name="Lucía",
            last_name="Ríos",
            email="lucia@example.com",
            password="Password123!",
        )
        self.paciente, _ = Paciente.new(
            self.user, "Lucía", "Ríos", "37888999", "lucia@example.com", telefono="2901550011"
        )
        self.perfil_url = reverse("accounts:perfil")
        self.editar_url = reverse("accounts:editar_perfil")
        self.solicitar_url = reverse("accounts:solicitar_medico")

    def test_vistas_protegidas_redirigen_usuario_anonimo(self):
        for url in [self.perfil_url, self.editar_url, self.solicitar_url]:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 302)
            self.assertIn(reverse("accounts:login"), resp.url)

    def test_ver_y_editar_perfil_paciente(self):
        self.client.login(username="pac_perfil", password="Password123!")

        resp_get = self.client.get(self.perfil_url)
        self.assertEqual(resp_get.status_code, 200)
        self.assertContains(resp_get, "37888999")

        resp_post = self.client.post(
            self.editar_url,
            {
                "nombre": "Lucía Belén",
                "apellido": "Ríos",
                "dni": "37888999",
                "email": "lucia.nueva@example.com",
                "telefono": "2901998877",
                "obra_social": "",
            },
        )
        self.assertRedirects(resp_post, self.perfil_url)

        self.paciente.refresh_from_db()
        self.user.refresh_from_db()
        self.assertEqual(self.paciente.nombre, "Lucía Belén")
        self.assertEqual(self.paciente.telefono, "2901998877")
        self.assertEqual(self.user.email, "lucia.nueva@example.com")

    def test_flujo_solicitar_medico_y_bloqueos_de_rol(self):
        self.client.login(username="pac_perfil", password="Password123!")

        resp = self.client.post(
            self.solicitar_url,
            {
                "nombre": "Lucía",
                "apellido": "Ríos",
                "matricula": "MP-5544",
                "especialidad": self.especialidad.pk,
            },
        )
        self.assertRedirects(resp, self.perfil_url)
        solicitud = SolicitudMedico.objects.get(usuario=self.user)
        self.assertEqual(solicitud.estado, SolicitudMedico.Estado.PENDIENTE)

        # Intentar enviar otra solicitud mientras hay una pendiente devuelve error en el form
        resp_dup = self.client.post(
            self.solicitar_url,
            {
                "nombre": "Lucía",
                "apellido": "Ríos",
                "matricula": "MP-5544",
                "especialidad": self.especialidad.pk,
            },
        )
        self.assertEqual(resp_dup.status_code, 200)
        self.assertEqual(SolicitudMedico.objects.filter(usuario=self.user).count(), 1)

        # Admin aprueba la solicitud -> el usuario ahora es médico y ya no puede acceder a solicitar_medico
        solicitud.aprobar()
        resp_ya_medico = self.client.get(self.solicitar_url)
        self.assertRedirects(resp_ya_medico, self.perfil_url)