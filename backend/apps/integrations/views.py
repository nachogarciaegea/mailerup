"""Endpoint de correo transaccional.

Permite que aplicaciones externas (p. ej. la web de nachogarciaegea.com alojada
en Railway) envíen correos puntuales —enlaces de acceso, avisos— a través de
Mailerup, usando el remitente y el proveedor ya configurados aquí.

Existe porque muchos PaaS bloquean los puertos SMTP salientes: la app externa no
puede hablar SMTP con ningún servidor, pero sí HTTPS con este endpoint, y el
envío real ocurre desde este servidor, donde el SMTP sí funciona.

No es para envíos masivos: para eso están las campañas.
"""

import logging

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from apps.accounts.authentication import ApiKeyAuthentication
from apps.accounts.serializers import get_admin_user
from .email_sender import get_sender

logger = logging.getLogger(__name__)

MAX_SUBJECT = 300
MAX_HTML = 200_000


class _TransactionalIPThrottle(SimpleRateThrottle):
    """Límite por IP evaluado ANTES de autenticar, para que una ráfaga de keys
    inválidas no quede sin control (DRF evalúa los throttles tras la auth, y un
    AuthenticationFailed se salta esa comprobación)."""

    scope = "transactional_ip"

    def get_cache_key(self, request, view):
        return self.cache_format % {"scope": self.scope, "ident": self.get_ident(request)}


class _TransactionalKeyThrottle(SimpleRateThrottle):
    """Límite por API key. Todas las keys autentican como el admin compartido,
    así que un ScopedRateThrottle las metería en un mismo cubo; esto aísla cada
    integración usando request.auth (la instancia ApiKey)."""

    scope = "transactional"

    def get_cache_key(self, request, view):
        key = getattr(request, "auth", None)
        ident = getattr(key, "pk", None) or self.get_ident(request)
        return self.cache_format % {"scope": self.scope, "ident": ident}


class TransactionalSendView(APIView):
    """Envía un correo suelto. `Authorization: Bearer <api-key>`.

    Body: {"to": "...", "subject": "...", "html": "...", "text": "..." (opcional),
           "to_name": "..." (opcional)}

    Solo POST. El remitente NO lo elige quien llama: se toma de la configuración
    del admin, de modo que una key filtrada no permite suplantar otro dominio.
    """

    authentication_classes = [ApiKeyAuthentication]
    permission_classes = [IsAuthenticated]
    throttle_classes = [_TransactionalKeyThrottle]

    def initial(self, request, *args, **kwargs):
        ip_throttle = _TransactionalIPThrottle()
        if not ip_throttle.allow_request(request, self):
            self.throttled(request, ip_throttle.wait())
        super().initial(request, *args, **kwargs)

    def post(self, request):
        to_email = (request.data.get("to") or "").strip().lower()
        subject = (request.data.get("subject") or "").strip()
        html = request.data.get("html") or ""
        text = request.data.get("text") or ""
        to_name = (request.data.get("to_name") or "").strip()

        if not to_email:
            return Response({"detail": "to requerido"}, status=400)
        try:
            validate_email(to_email)   # rechaza direcciones mal formadas o con saltos de línea
        except ValidationError:
            return Response({"detail": "to inválido"}, status=400)
        if not subject:
            return Response({"detail": "subject requerido"}, status=400)
        if not html and not text:
            return Response({"detail": "html o text requerido"}, status=400)
        if len(subject) > MAX_SUBJECT:
            return Response({"detail": "subject demasiado largo"}, status=400)
        if len(html) > MAX_HTML or len(text) > MAX_HTML:
            return Response({"detail": "cuerpo demasiado largo"}, status=400)

        # Remitente: el de la ZONA asignada a la API key, si la tiene; si no,
        # el del admin compartido (compatibilidad con las keys emitidas antes
        # de que existiera ApiKey.zona, p. ej. la de onepage). En ningún caso
        # lo elige quien llama. El transporte SMTP sigue siendo el único y
        # global del admin, igual que en las campañas por zona (ver
        # apps/zonas/models.py): la zona solo cambia la identidad.
        shared = get_admin_user() or request.user
        zona = getattr(request.auth, "zona", None)
        if zona is not None and (zona.from_email or "").strip():
            from_email = zona.from_email.strip()
            from_name = (zona.from_name or "").strip()
        else:
            from_email = (shared.from_email or "").strip()
            from_name = (shared.from_name or "").strip()
        if not from_email:
            return Response(
                {"detail": "Remitente no configurado en Mailerup."}, status=503
            )

        sender = get_sender(shared)
        try:
            sender.send(
                to_email=to_email,
                to_name=to_name or to_email,
                from_name=from_name or from_email,
                from_email=from_email,
                subject=subject,
                html=html or f"<pre>{text}</pre>",
            )
        except Exception:
            # No se devuelve el detalle del proveedor: podría filtrar credenciales
            # o rutas internas a quien llama.
            logger.exception("Fallo enviando correo transaccional a %s", to_email)
            return Response({"detail": "No se pudo enviar el correo."}, status=502)

        return Response({"sent": True}, status=200)
