"""Capa de servicios. Todo vive dentro de «Gestionar actividades académicas».

ActividadRepositorio -> patrón Repository (acceso a datos sobre el ORM de Django).
ActividadServicio    -> patrón Facade (valida, usa el repositorio y filtra siempre por el estudiante).
"""
from django.core.mail import send_mail
from django.db.models import Case, IntegerField, Value, When
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.crypto import get_random_string

from .models import Actividad, Asignatura, Estudiante


class ActividadRepositorio:
    @staticmethod
    def por_estudiante(estudiante):
        orden = Case(When(prioridad="Alta", then=Value(0)), When(prioridad="Media", then=Value(1)),
                     default=Value(2), output_field=IntegerField())
        return (Actividad.objects.filter(asignatura__estudiante=estudiante)
                .select_related("asignatura").annotate(orden=orden).order_by("fecha_vencimiento", "orden"))

    @classmethod
    def buscar_por_filtros(cls, estudiante, estado="", asignatura=None, desde=None, hasta=None):
        qs, hoy = cls.por_estudiante(estudiante), timezone.localdate()
        if estado == "Vencida":
            qs = qs.filter(estado="Pendiente", fecha_vencimiento__lt=hoy)
        elif estado == "Pendiente":
            qs = qs.filter(estado="Pendiente", fecha_vencimiento__gte=hoy)
        elif estado == "Completada":
            qs = qs.filter(estado="Completada")
        if asignatura:
            qs = qs.filter(asignatura=asignatura)
        if desde:
            qs = qs.filter(fecha_vencimiento__gte=desde)
        if hasta:
            qs = qs.filter(fecha_vencimiento__lte=hasta)
        return qs


class ActividadServicio:
    def __init__(self, estudiante):
        self.estudiante = estudiante
        self.repo = ActividadRepositorio

    def asignaturas(self):
        return Asignatura.objects.filter(estudiante=self.estudiante)

    def agregar_asignatura(self, nombre):
        return Asignatura.objects.create(nombre=nombre, estudiante=self.estudiante)

    def consultar(self, **filtros):
        return self.repo.buscar_por_filtros(self.estudiante, **filtros)

    def obtener(self, pk):
        return get_object_or_404(self.repo.por_estudiante(self.estudiante), pk=pk)

    def proximas(self, n=5):
        return self.consultar(estado="Pendiente")[:n]

    def altas(self, n=5):
        return self.consultar().filter(estado="Pendiente", prioridad="Alta")[:n]

    def vencidas(self):
        return self.consultar(estado="Vencida").count()

    def registrar(self, **datos):
        return Actividad.objects.create(**datos)

    def modificar(self, pk, **datos):
        actividad = self.obtener(pk)
        for campo, valor in datos.items():
            setattr(actividad, campo, valor)
        actividad.save()
        return actividad

    def eliminar(self, pk):
        self.obtener(pk).delete()

    def marcar_completada(self, pk):
        actividad = self.obtener(pk)
        if actividad.estado == "Completada":
            raise ValueError("Esa actividad ya estaba completada.")
        actividad.marcar_completada()


class AutenticacionServicio:
    @staticmethod
    def registrar_cuenta(rut, nombre, correo, password):
        return Estudiante.objects.create_user(rut, nombre, correo, password)

    @staticmethod
    def recuperar_contrasena(correo):
        try:
            estudiante = Estudiante.objects.get(correo__iexact=correo.strip())
        except Estudiante.DoesNotExist:
            raise ValueError("No hay ninguna cuenta con ese correo.")
        temporal = get_random_string(8)
        estudiante.set_password(temporal)
        estudiante.save(update_fields=["password"])
        send_mail("Recuperación de contraseña",
                  f"Tu contraseña temporal es: {temporal}", None, [estudiante.correo])
        return temporal
