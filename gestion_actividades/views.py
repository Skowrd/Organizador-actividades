from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login as auth_login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .forms import (ActividadForm, AsignaturaForm, FiltroForm, RecuperarForm, RegistroForm)
from .servicios import ActividadServicio, AutenticacionServicio

PLANTILLA = "gestion_actividades/formulario.html"


def registro(request):
    form = RegistroForm(request.POST or None)
    if form.is_valid():
        estudiante = AutenticacionServicio.registrar_cuenta(**form.cleaned_data)
        auth_login(request, estudiante)
        messages.success(request, "Cuenta creada. ¡Bienvenido!")
        return redirect("panel")
    return render(request, PLANTILLA, {"titulo": "Crear cuenta", "form": form, "boton": "Crear cuenta",
                                       "enlaces": [("login", "Ya tengo cuenta")]})


def recuperar(request):
    form = RecuperarForm(request.POST or None)
    if form.is_valid():
        try:
            temporal = AutenticacionServicio.recuperar_contrasena(form.cleaned_data["correo"])
        except ValueError as e:
            form.add_error("correo", str(e))
        else:
            messages.success(request, "Enviamos una contraseña temporal a tu correo.")
            if settings.DEBUG:  # prototipo sin servidor de correo
                messages.info(request, f"Prototipo sin servidor de correo. Tu contraseña temporal es: {temporal}")
            return redirect("login")
    return render(request, PLANTILLA, {"titulo": "Recuperar contraseña", "form": form,
                                       "boton": "Enviar contraseña temporal", "enlaces": [("login", "Volver a ingresar")]})


@login_required
def panel(request):
    s = ActividadServicio(request.user)
    return render(request, "gestion_actividades/panel.html", {
        "proximas": s.proximas(), "altas": s.altas(), "vencidas": s.vencidas(), "total": s.consultar().count()})


@login_required
def consulta(request):
    s = ActividadServicio(request.user)
    form = FiltroForm(request.GET or None, estudiante=request.user)
    filtros = form.cleaned_data if form.is_valid() else {}
    return render(request, "gestion_actividades/consulta.html", {"form": form, "actividades": s.consultar(**filtros)})


@login_required
def registrar(request):
    s = ActividadServicio(request.user)
    if not s.asignaturas().exists():
        messages.info(request, "Primero agrega una asignatura para poder registrar actividades.")
        return redirect("asignatura_nueva")
    form = ActividadForm(request.POST or None, estudiante=request.user)
    if form.is_valid():
        s.registrar(**form.cleaned_data)
        messages.success(request, "Actividad registrada.")
        return redirect("consulta")
    return render(request, PLANTILLA, {"titulo": "Registrar actividad", "form": form, "boton": "Guardar",
                                       "cancelar": "panel", "enlaces": [("asignatura_nueva", "Agregar asignatura")]})


@login_required
def modificar(request, pk):
    s = ActividadServicio(request.user)
    form = ActividadForm(request.POST or None, instance=s.obtener(pk), estudiante=request.user)
    if form.is_valid():
        s.modificar(pk, **form.cleaned_data)
        messages.success(request, "Actividad actualizada.")
        return redirect("consulta")
    return render(request, PLANTILLA, {"titulo": "Modificar actividad", "form": form, "boton": "Guardar",
                                       "cancelar": "consulta"})


@login_required
def eliminar(request, pk):
    s = ActividadServicio(request.user)
    actividad = s.obtener(pk)
    if request.method == "POST":
        s.eliminar(pk)
        messages.success(request, "Actividad eliminada.")
        return redirect("consulta")
    return render(request, "gestion_actividades/eliminar.html", {"actividad": actividad})


@login_required
@require_POST
def completar(request, pk):
    try:
        ActividadServicio(request.user).marcar_completada(pk)
        messages.success(request, "Actividad completada.")
    except ValueError as e:
        messages.info(request, str(e))
    return redirect("consulta")


@login_required
def asignatura_nueva(request):
    form = AsignaturaForm(request.POST or None, estudiante=request.user)
    if form.is_valid():
        ActividadServicio(request.user).agregar_asignatura(form.cleaned_data["nombre"])
        messages.success(request, "Asignatura agregada.")
        return redirect("registrar")
    return render(request, PLANTILLA, {"titulo": "Agregar asignatura", "form": form, "boton": "Agregar",
                                       "cancelar": "panel"})
