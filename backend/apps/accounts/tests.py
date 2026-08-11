from unittest.mock import patch

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from apps.zonas.models import Zona
from .models import ApiKey

User = get_user_model()


class _FakeSender:
    """Registra con qué remitente se llamó .send(), sin tocar la red."""

    def __init__(self):
        self.calls = []

    def send(self, to_email, to_name, from_name, from_email, subject, html, **kw):
        self.calls.append({"from_name": from_name, "from_email": from_email, "to": to_email})
        return "fake-msg-id"


class TransactionalSendZonaTests(APITestCase):
    """POST /api/transactional/send/: el remitente sale de la zona de la API
    key cuando la tiene, y del admin compartido cuando no (compatibilidad con
    keys emitidas antes de que existiera este campo, p. ej. la de onepage)."""

    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin", email="admin@ejemplo.com", password="x", is_staff=True,
            from_name="MailerUp", from_email="admin@global.test",
        )
        self.zona = Zona.objects.create(
            user=self.admin, name="Defenfy",
            from_name="Defenfy", from_email="no-responder@defenfy.com",
        )
        self.key_sin_zona, self.raw_sin_zona = ApiKey.generate(user=self.admin, name="Onepage")
        self.key_con_zona, self.raw_con_zona = ApiKey.generate(user=self.admin, name="Defenfy", zona=self.zona)

    def _post(self, raw_key, **overrides):
        body = {"to": "destino@ejemplo.com", "subject": "Verifica tu cuenta", "html": "<p>hola</p>"}
        body.update(overrides)
        return self.client.post(
            "/api/transactional/send/", body, format="json",
            HTTP_AUTHORIZATION=f"Bearer {raw_key}",
        )

    def test_key_sin_zona_usa_remitente_del_admin(self):
        fake = _FakeSender()
        # La vista importa get_sender con `from .email_sender import get_sender`,
        # así que hay que parchear el nombre YA IMPORTADO en views, no el módulo origen.
        with patch("apps.integrations.views.get_sender", return_value=fake):
            resp = self._post(self.raw_sin_zona)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(fake.calls[0]["from_email"], "admin@global.test")
        self.assertEqual(fake.calls[0]["from_name"], "MailerUp")

    def test_key_con_zona_usa_remitente_de_la_zona(self):
        fake = _FakeSender()
        with patch("apps.integrations.views.get_sender", return_value=fake):
            resp = self._post(self.raw_con_zona)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(fake.calls[0]["from_email"], "no-responder@defenfy.com")
        self.assertEqual(fake.calls[0]["from_name"], "Defenfy")

    def test_key_invalida_se_rechaza(self):
        resp = self._post("esto-no-es-una-key-valida")
        self.assertEqual(resp.status_code, 401)

    def test_cuerpo_incompleto_se_rechaza(self):
        fake = _FakeSender()
        with patch("apps.integrations.views.get_sender", return_value=fake):
            resp = self._post(self.raw_con_zona, html="")
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(fake.calls, [])


class ApiKeyZonaIsolationTests(APITestCase):
    """POST /api/auth/api-keys/: no debe poder colgarse una key de una zona
    ajena al propietario compartido (mismo patrón que subscriber_list en
    CampaignSerializer, evita IDOR/CWE-639)."""

    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin", email="admin@ejemplo.com", password="x", is_staff=True,
        )
        self.otro = User.objects.create_user(
            username="otro", email="otro@ejemplo.com", password="x", is_staff=False,
        )
        self.zona_propia = Zona.objects.create(user=self.admin, name="Defenfy", from_email="a@defenfy.com")
        self.zona_ajena = Zona.objects.create(user=self.otro, name="Ajena", from_email="a@ajena.com")
        self.client.force_authenticate(self.admin)

    def test_zona_propia_se_acepta(self):
        resp = self.client.post("/api/auth/api-keys/", {"name": "k", "zona": str(self.zona_propia.pk)}, format="json")
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data["zona"], self.zona_propia.pk)

    def test_zona_ajena_se_rechaza(self):
        resp = self.client.post("/api/auth/api-keys/", {"name": "k", "zona": str(self.zona_ajena.pk)}, format="json")
        self.assertEqual(resp.status_code, 400)
        self.assertFalse(ApiKey.objects.filter(name="k").exists())

    def test_sin_zona_sigue_funcionando(self):
        resp = self.client.post("/api/auth/api-keys/", {"name": "k"}, format="json")
        self.assertEqual(resp.status_code, 201)
        self.assertIsNone(resp.data["zona"])
