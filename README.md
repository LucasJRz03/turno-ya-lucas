# TurnoYa 🏥

Sistema web de gestión de turnos médicos desarrollado con Django 5.1+.  
Permite registrar médicos, pacientes, turnos, especialidades, obras sociales y agendas médicas con franjas horarias + ausencias con reprogramación automáticas on autenticación de usuarios y panel de administración.

---

## 🛠️ Stack

| Tecnología | Versión |
|------------|---------|
| Python | 3.13+ |
| Django | 5.1+ |
| Base de datos | SQLite (desarrollo) |
| Frontend | Bootstrap 5 |
| Tests | `django.test.TestCase` |
| Control de versiones | Git + GitHub |

---

## ✨ Funcionalidades

- 🔐 Registro, login y logout de usuarios
- 👨‍⚕️ Gestión de médicos y especialidades
- 🧑 Gestión de pacientes
- 📅 Solicitud, confirmación y cancelación de turnos
- 📊 Panel de inicio con estadísticas del día
- 🛠️ Panel de administración Django configurado
- 📱 Interfaz responsiva con Bootstrap 5

---

## 👥 Integrantes

| Nombre | Usuario GitHub |
|--------|---------------|
| Lucas Rodríguez | [LucasJRz03](https://github.com/LucasJRz03) |
| ... | [@usuario](https://github.com/usuario) |
| ... | [@usuario](https://github.com/usuario) |

---

## 🚀 Instalación y uso

### 1. Clonar el repositorio

```bash
git clone https://github.com/usuario/turnoya.git
cd turnoya
```

### 2. Crear y activar el entorno virtual

```bash
# Windows
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 4. Aplicar migraciones y datos de prueba

```bash
python manage.py migrate
python manage.py loaddata app/fixtures/datos_iniciales.json
python manage.py shell -c "from django.contrib.auth.models import User; [u.set_password('prueba1234') or u.save() for u in User.objects.all()]"
```

### 5. Crear superusuario (para el panel admin)

```bash
python manage.py createsuperuser
```

### 6. Correr el servidor de desarrollo

```bash
python manage.py runserver
```

Accedé a [http://localhost:8000](http://localhost:8000)  
Panel admin: [http://localhost:8000/admin](http://localhost:8000/admin)

---

## 🧪 Correr los tests

```bash
# Todos los tests con detalle
python manage.py test -v 2

# Solo tests de modelos
python manage.py test app.tests.test_models -v 2

# Solo tests de vistas
python manage.py test app.tests.test_views -v 2

# Solo test de autenticación, perfiles y solicitudes de médico
python manage.py test accounts -v 2
```

---

## 🔑 Credenciales de prueba

> ⚠️ Solo para uso del corrector en entorno de desarrollo local.
> Disponible tras cargar app/fixtures/datos_iniciales.json 

| Rol | Usuario | Contraseña | Descripción |
|-----|---------|-----------|--------------| 
| Administrador | `admin` | `prueba1234` | Acceso completo al panel `/admin/` y aprobación de médicos |
| Médico | `dr_perez` | `prueba1234` | Dr. Juan Peréz (Cardiología) - Con franjas y turnos asignados |
| Médico | `dra_gonzalez` | `prueba1234` | Dra. María Gonzáles (Pediatría) |
| Paciente | `pepe` | `prueba1234` | Paciente afiliado a OSEF con turno confirmado y recordatorios |
| Paciente | `laura_p` | `prueba1234` | Paciente afiliada a OSDE con turno pendiente |
|Paciente | `carlos_p` | `prueba1234` | Paciente afiliado a Swiss Medical |
| Paciente | `ana_p` | `prueba1234` | Paciente particular |
---

## 📁 Estructura del proyecto

```
turno-ya/
├── turnoya/                     # Configuración global del proyecto
│   ├── settings.py              # Apps instaladas, zona horaria, templates y rutas de auth
│   └── urls.py                  # Enrutamiento raíz y títulos del panel admin
├── accounts/                    # App de autenticación, perfiles y roles
│   ├── models.py                # Modelo SolicitudMedico (patrón validate/new/update)
│   ├── forms.py                 # BootstrapFormMixin, Registro, Login, Edición de perfil y Solicitud
│   ├── views.py                 # CBVs de login, logout, registro, perfil y solicitud médica
│   ├── urls.py                  # Rutas con app_name = "accounts"
│   ├── admin.py                 # Gestión y aprobación en lote de solicitudes médicas
│   ├── tests.py                 # Tests unitarios y de vistas de accounts
│   └── templates/
│       ├── registration/        # login.html, registro.html
│       └── accounts/            # perfil.html, editar_perfil.html, solicitar_medico.html
├── app/                         # App principal del dominio clínico
│   ├── models.py                # Especialidad, ObraSocial, Medico, Paciente, FranjaHoraria, Ausencia, Turno, Recordatorio
│   ├── forms.py                 # Formularios clínicos con validaciones y estilos Bootstrap 5
│   ├── views.py                 # CBVs protegidas para médicos, turnos, ausencias, franjas, historial y recordatorios
│   ├── urls.py                  # Rutas con app_name = "app"
│   ├── admin.py                 # Personalización avanzada del admin con inlines y acciones
│   ├── fixtures/
│   │   └── datos_iniciales.json # Grupos, usuarios, especialidades, médicos, pacientes y turnos de prueba
│   ├── migrations/              # Migraciones de base de datos
│   ├── templates/
│   │   ├── base.html            # Plantilla base con navbar dinámica y mensajes flash
│   │   └── clinica/             # Templates de todas las vistas clínicas
│   └── tests/
│       ├── test_models.py       # Tests unitarios de modelos y reglas de negocio
│       └── test_views.py        # Tests de integración de vistas y permisos
├── docs/
│   └── capturas/                # Capturas de pantalla del sistema
├── manage.py
├── requirements.txt
└── .gitignore
```

---

## 🖼️ Capturas

### Inicio
![Pantalla de inicio](docs/screenshots/inicio-vista-admin.png)

### Inicio (vista medico/paciente)
- Vista médico:
![Pantalla de inicio vista médico](docs/screenshots/inicio-vista-medico.png)
- Vista paciente:
![Pantalla de inicio vista paciente](docs/screenshots/inicio-vista-paciente.png)

### Lista de turnos
![Lista de turnos](docs/screenshots/turnos.png)

### Panel de administración
![Admin](docs/screenshots/panel-admin.png)

### Login
![Login](docs/screenshots/login.png)

### Registro
![Registrarse](docs/screenshots/registro.png)

---

## 🧩 Decisiones de diseño

Describir aquí:
- **Por qué eligieron este dominio**
Fue asignado por la catedra, no se cambio porque es muy aplicable.

- **Cómo organizaron las responsabilidades entre modelos y vistas**
Se separó el proyecto en 2 aplicaciones con cada una, con ciertas responsabilidades: `accounts` (autenticación, gestión de perfiles, grupos y postulaciones médicas mediante `SolicitudMedico`) y `app` (lógica clínica: `Especialidad`, `ObraSocial`, `Medico`, `Paciente`, `FranjaHoraria`, `Ausencia`, `Turno` y `Recordatorio`).
   * **Modelos**: Implementados con un patrón estricto y unificado (`validate()`, `new()` y `update(**kwargs)`). `validate()` es un `@classmethod` puro que verifica reglas sin consultar la base de datos; `new()` y `update()` invocan `validate()`, comprueban integridad contra la BD y encapsulan las transiciones de estado (`confirmar()`, `cancelar()`, `reprogramar_turnos_afectados()`, `aprobar()`).
   * **Vistas (100% CBV):** Utilizamos exclusivamente Class-Based Views (`ListView`, `DetailView`, `CreateView`, `UpdateView`, `FormView`, `TemplateView`, `View`). En `CreateView` y `UpdateView`, sobrescribimos `form_valid()` para delegar la persistencia a `Modelo.new()` o `instancia.update()` en lugar de usar `form.save()`, inyectando los errores del dominio en el formulario con `form.add_error()` si alguna regla falla.

- **Qué validaciones decidieron poner en el modelo vs. en el formulario**
El modelo es la parte fuerte del negocio. Las reglas críticas de dominio (unicidad de DNI, matrícula o especialidad, rangos horarios válidos, no superposición de turnos en ventanas de 30 minutos, franjas de atención y ausencias médicas) viven en `validate()`, `new()` y `update()` del modelo para garantizar integridad sin importar desde dónde se invoquen (vistas web, panel admin o tests).
Los formularios (`forms.py`) se encargan de la validación de tipos/formatos de entrada (widgets `datetime-local`, `date`, `time`), de inyectar las clases CSS de Bootstrap 5 mediante `BootstrapFormMixin`, y de actuar como puente mostrando al usuario tanto errores de campo como errores globales del dominio.

- **Como se desarrolló**
Se desarrolló de forma iterativa e incremental en etapas cubiertas con commits semánticos (`feat:`, `fix:`, `refactor:`, `test:`, `docs:`):
  1. Modelado del dominio clínico en `app/models.py` y de postulaciones en `accounts/models.py` siguiendo el patrón `validate`/`new`/`update`.
  2. Configuración del panel de administración nativo de Django (`app/admin.py` y `accounts/admin.py`) con `@admin.register`, `inlines`, filtros y acciones en lote.
  3. Implementación de formularios con Bootstrap 5 y vistas basadas en clases protegidas con mixins de permisos (`LoginRequiredMixin`, `PacienteRequiredMixin`, `MedicoRequiredMixin`, `StaffOrMedicoRequiredMixin`).
  4. Desarrollo de templates responsivos con herencia desde `base.html`, navbar dinámica según rol, fixture completo (`datos_iniciales.json`) y baterías de tests unitarios y de integración con `django.test.TestCase`.

- **Cualquier decisión de diseño no obvia (ej: por qué usaron FBV en lugar de CBV, cómo manejaron la relación User ↔ Paciente, etc.)**
  - **Uso de `User` nativo + `Group` en lugar de `CustomUser`:** Se mantuvo `django.contrib.auth.models.User` con grupos (`Pacientes`, `Medicos`, `Administradores`) y perfiles vinculados por `OneToOneField` (`Paciente`,`Medico`), cumpliendo estrictamente con el diagrama de la cátedra.
  - **Relación `Medico.usuario` opcional (`null=True, blank=True`):** Permite dar de alta médicos de catálogo desde el panel `/admin` o desde fixtures sin requerir una cuenta de usuario previa, y vincularlos posteriormente cuando un profesional se registra y su `SolicitudMedico` es aprobada.
  - **`update(**kwargs)` con exclusión de PK (`exclude_pk`) y control de cambios:** Al editar instancias (como cargar observaciones clínicas en un turno ya existente), las validaciones de unicidad excluyen la propia instancia (`exclude(pk=self.pk)`) y las validaciones de disponibilidad horaria solo se reevalúan si cambió la fecha/hora o el médico, evitando falsos positivos.
  * **Redirección inteligente al iniciar sesión:** Se sobrescribió `get_success_url()` en `UsuarioLoginView` para redirigir automáticamente a los usuarios administradores (`is_staff`) directo a `/admin/`, mientras que pacientes y médicos ingresan al panel principal (`app:home`).


---

## ⭐ Funcionalidades opcionales implementadas

- [x] Vista "Mis turnos" para el paciente autenticado
- [x] Mensajes flash con `django.contrib.messages`
- [x] Paginación en lista de turnos
- [x] Permisos diferenciados por grupo
- [x] Tests de integración (flujo completo)

---

## 🐛 Problemas comunes

| Problema | Solución |
|----------|----------|
| `OperationalError: no such table` | Corré `python manage.py migrate` |
| `No module named django` | Activá el entorno virtual |
| Página en blanco o error 500 | Revisá la consola donde corre `runserver` |
| Login no redirige bien | Verificá `LOGIN_REDIRECT_URL` en `settings.py` |