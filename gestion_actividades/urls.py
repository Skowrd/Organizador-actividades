from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from . import views
from .forms import LoginForm

urlpatterns = [
    path("ingresar/", LoginView.as_view(
        template_name=views.PLANTILLA, authentication_form=LoginForm, redirect_authenticated_user=True,
        extra_context={"titulo": "Ingresar", "boton": "Ingresar",
                       "enlaces": [("registro", "Crear cuenta"), ("recuperar", "Recuperar contraseña")]}), name="login"),
    path("salir/", LogoutView.as_view(next_page="login"), name="logout"),
    path("registro/", views.registro, name="registro"),
    path("recuperar/", views.recuperar, name="recuperar"),
    path("", views.panel, name="panel"),
    path("actividades/", views.consulta, name="consulta"),
    path("actividades/nueva/", views.registrar, name="registrar"),
    path("actividades/<int:pk>/modificar/", views.modificar, name="modificar"),
    path("actividades/<int:pk>/eliminar/", views.eliminar, name="eliminar"),
    path("actividades/<int:pk>/completar/", views.completar, name="completar"),
    path("asignaturas/nueva/", views.asignatura_nueva, name="asignatura_nueva"),
]
