from django.contrib.sessions.models import Session
from django.http import HttpResponse
from django.utils import timezone


class LimiteUsuariosConcurrentesMiddleware:
    """Limita el acceso simultáneo a un máximo de 10 sesiones activas (CP-REND-001)."""
    MAX_SESIONES = 10

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path in ("/ingresar/", "/registro/") and request.method == "POST":
            sesiones_activas = Session.objects.filter(expire_date__gt=timezone.now()).count()
            if not request.session.session_key and sesiones_activas >= self.MAX_SESIONES:
                return HttpResponse(
                    "<h1>503 - Servidor al máximo de capacidad</h1>"
                    "<p>Se alcanzó el límite de 10 usuarios concurrentes. Intenta nuevamente en unos minutos.</p>",
                    status=503,
                )
        return self.get_response(request)
