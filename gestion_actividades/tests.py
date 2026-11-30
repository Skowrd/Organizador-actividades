from datetime import timedelta

from django.contrib.sessions.backends.db import SessionStore
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import RegistroForm
from .models import Actividad, Asignatura, Estudiante, rut_valido
from .servicios import ActividadServicio


class OrganizadorPruebasAutomatizadas(TestCase):
    def setUp(self):
        self.hoy = timezone.localdate()
        self.est_a = Estudiante.objects.create_user(
            "12.345.678-5", "Diego Cruz", "diego@inacapmail.cl", "clave123"
        )
        self.est_b = Estudiante.objects.create_user(
            "11.111.111-1", "Otro Estudiante", "otro@inacapmail.cl", "clave123"
        )
        self.asig_a = Asignatura.objects.create(
            nombre="Ingeniería de Software", estudiante=self.est_a
        )

    def test_01_normalizacion_y_validacion_rut(self):
        """Valida dígito verificador y normalización sin puntos ni guion."""
        self.assertTrue(rut_valido("12.345.678-5"))
        self.assertFalse(rut_valido("12.345.678-0"))
        self.assertEqual(self.est_a.rut, "123456785")

        form_invalido = RegistroForm(
            data={
                "rut": "12.345.678-0",
                "nombre": "Test",
                "correo": "test@inacapmail.cl",
                "password": "password123",
            }
        )
        self.assertFalse(form_invalido.is_valid())
        self.assertIn("rut", form_invalido.errors)

    def test_02_calculo_actividades_vencidas_y_proximas(self):
        """Verifica estado_visible, conteo de vencidas y exclusión en próximas."""
        vencida = Actividad.objects.create(
            asignatura=self.asig_a,
            titulo="Informe atrasado",
            fecha_vencimiento=self.hoy - timedelta(days=2),
            prioridad="Alta",
        )
        proxima = Actividad.objects.create(
            asignatura=self.asig_a,
            titulo="Evaluación III",
            fecha_vencimiento=self.hoy + timedelta(days=3),
            prioridad="Media",
        )
        servicio = ActividadServicio(self.est_a)

        self.assertEqual(vencida.estado_visible, "Vencida")
        self.assertEqual(proxima.estado_visible, "Pendiente")
        self.assertEqual(servicio.vencidas(), 1)
        self.assertEqual(list(servicio.proximas()), [proxima])

    def test_03_flujo_creacion_y_edicion_actividad(self):
        """Prueba creación válida, bloqueo de fecha pasada y edición vía HTTP."""
        self.client.force_login(self.est_a)

        resp_err = self.client.post(
            reverse("registrar"),
            {
                "asignatura": self.asig_a.id,
                "titulo": "Tarea pasada",
                "tipo": "Tarea",
                "fecha_vencimiento": (self.hoy - timedelta(days=1)).isoformat(),
                "prioridad": "Baja",
            },
        )
        self.assertEqual(resp_err.status_code, 200)
        self.assertEqual(Actividad.objects.count(), 0)

        resp_ok = self.client.post(
            reverse("registrar"),
            {
                "asignatura": self.asig_a.id,
                "titulo": "Proyecto Django",
                "tipo": "Proyecto",
                "fecha_vencimiento": (self.hoy + timedelta(days=5)).isoformat(),
                "prioridad": "Alta",
                "descripcion": "Entrega final",
            },
        )
        self.assertEqual(resp_ok.status_code, 302)
        act = Actividad.objects.get()
        self.assertEqual(act.estado, "Pendiente")

        resp_ed = self.client.post(
            reverse("modificar", args=[act.id]),
            {
                "asignatura": self.asig_a.id,
                "titulo": "Proyecto Django Actualizado",
                "tipo": "Proyecto",
                "fecha_vencimiento": (self.hoy + timedelta(days=7)).isoformat(),
                "prioridad": "Media",
                "estado": "Pendiente",
                "descripcion": "Reprogramado",
            },
        )
        self.assertEqual(resp_ed.status_code, 302)
        act.refresh_from_db()
        self.assertEqual(act.titulo, "Proyecto Django Actualizado")
        self.assertEqual(act.prioridad, "Media")

    def test_04_aislamiento_datos_entre_estudiantes(self):
        """Comprueba que un estudiante no vea ni modifique actividades ajenas."""
        act_a = Actividad.objects.create(
            asignatura=self.asig_a,
            titulo="Privada de Diego",
            fecha_vencimiento=self.hoy + timedelta(days=2),
        )
        servicio_b = ActividadServicio(self.est_b)
        self.assertEqual(servicio_b.consultar().count(), 0)

        self.client.force_login(self.est_b)
        resp_mod = self.client.get(reverse("modificar", args=[act_a.id]))
        resp_del = self.client.post(reverse("eliminar", args=[act_a.id]))
        self.assertEqual(resp_mod.status_code, 404)
        self.assertEqual(resp_del.status_code, 404)

    def test_05_rechaza_inicio_con_10_sesiones_activas(self):
        """Simula 10 sesiones existentes y comprueba el rechazo HTTP 503."""
        for i in range(10):
            sesion = SessionStore()
            sesion["usuario_simulado"] = i
            sesion.create()

        respuesta = self.client.post(
            reverse("login"),
            {"username": "11.111.111-1", "password": "clave123"},
        )
        self.assertEqual(respuesta.status_code, 503)
