# accounts/urls
from django.urls import path
from accounts import views

app_name = "accounts"

urlpatterns = [
    path("login/", views.UsuarioLoginView.as_view(), name="login"),
    path("logout/", views.UsuarioLogoutView.as_view(), name="logout"),
    path("registro/", views.RegistroUsuarioView.as_view(), name="registro"),
    path("perfil/", views.PerfilUsuarioView.as_view(), name="perfil"),
    path("perfil/editar/", views.EditarPerfilView.as_view(), name="editar_perfil"),
    path("solicitar-medico/", views.SolicitarMedicoView.as_view(), name="solicitar_medico"),
]