import re

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone


def limpiar_rut(rut):
    return re.sub(r"[^0-9Kk]", "", rut or "").upper()


def rut_valido(rut):
    rut = limpiar_rut(rut)
    if not 8 <= len(rut) <= 9 or not rut[:-1].isdigit():
        return False
    suma, mult = 0, 2
    for d in reversed(rut[:-1]):
        suma += int(d) * mult
        mult = 2 if mult == 7 else mult + 1
    r = 11 - suma % 11
    return rut[-1] == ("0" if r == 11 else "K" if r == 10 else str(r))


class EstudianteManager(BaseUserManager):
    def create_user(self, rut, nombre, correo, password):
        e = self.model(rut=limpiar_rut(rut), nombre=nombre, correo=self.normalize_email(correo))
        e.set_password(password)
        e.save(using=self._db)
        return e


class Estudiante(AbstractBaseUser, PermissionsMixin):
    rut = models.CharField("RUT", max_length=9, unique=True)
    nombre = models.CharField(max_length=100)
    correo = models.EmailField(unique=True)
    is_active = models.BooleanField(default=True)

    USERNAME_FIELD = "rut"
    EMAIL_FIELD = "correo"
    REQUIRED_FIELDS = ["nombre", "correo"]
    objects = EstudianteManager()

    def __str__(self):
        return self.nombre


class Asignatura(models.Model):
    nombre = models.CharField(max_length=100)
    estudiante = models.ForeignKey(Estudiante, on_delete=models.CASCADE, related_name="asignaturas")

    class Meta:
        unique_together = ("nombre", "estudiante")
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class Actividad(models.Model):
    TIPOS = [(t, t) for t in ("Prueba", "Examen", "Trabajo", "Proyecto", "Tarea", "Otro")]
    PRIORIDADES = [(p, p) for p in ("Alta", "Media", "Baja")]
    ESTADOS = [("Pendiente", "Pendiente"), ("Completada", "Completada")]

    asignatura = models.ForeignKey(Asignatura, on_delete=models.CASCADE, related_name="actividades")
    titulo = models.CharField(max_length=80)
    descripcion = models.TextField(blank=True, max_length=300)
    tipo = models.CharField(max_length=20, choices=TIPOS, default="Prueba")
    fecha_vencimiento = models.DateField(db_index=True)
    estado = models.CharField(max_length=12, choices=ESTADOS, default="Pendiente")
    prioridad = models.CharField(max_length=5, choices=PRIORIDADES, default="Media")

    def esta_vencida(self):
        return self.estado == "Pendiente" and self.fecha_vencimiento < timezone.localdate()

    @property
    def estado_visible(self):
        return "Vencida" if self.esta_vencida() else self.estado

    def marcar_completada(self):
        self.estado = "Completada"
        self.save(update_fields=["estado"])

    def cambiar_prioridad(self, prioridad):
        self.prioridad = prioridad
        self.save(update_fields=["prioridad"])

    def __str__(self):
        return self.titulo
