from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from apps.campaigns.models import Campaign
from apps.subscribers.models import Subscriber, SubscriberList
from apps.zonas.models import Zona

User = get_user_model()


def resultados(response):
    """Datos de una respuesta, esté paginada (PageNumberPagination) o no."""
    if isinstance(response.data, dict) and "results" in response.data:
        return response.data["results"]
    return response.data


class ZonaApiTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin", email="admin@ejemplo.com", password="x", is_staff=True
        )
        self.client.force_authenticate(self.admin)

    def test_requiere_autenticacion(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get("/api/zonas/").status_code, 401)

    def test_listar_crea_la_zona_por_defecto_si_no_hay_ninguna(self):
        self.assertEqual(Zona.objects.count(), 0)
        resp = self.client.get("/api/zonas/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resultados(resp)), 1)
        self.assertEqual(Zona.objects.count(), 1)

    def test_crear_zona(self):
        resp = self.client.post(
            "/api/zonas/",
            {"name": "0xTHUG", "from_email": "newsletter@0xthug.com"},
            format="json",
        )
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data["slug"], "0xthug")

    def test_no_se_puede_borrar_la_unica_zona(self):
        zona = Zona.objects.create(user=self.admin, name="Unica")
        resp = self.client.delete(f"/api/zonas/{zona.pk}/")
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(Zona.objects.count(), 1)

    def test_no_se_ven_las_zonas_de_otro_propietario(self):
        otro = User.objects.create_user(
            username="otro", email="otro@ejemplo.com", password="x"
        )
        Zona.objects.create(user=otro, name="Ajena")
        resp = self.client.get("/api/zonas/")
        nombres = [z["name"] for z in resultados(resp)]
        self.assertNotIn("Ajena", nombres)


class AislamientoApiPorZonaTests(APITestCase):
    """Los endpoints existentes solo deben devolver datos de la zona activa."""

    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin", email="admin@ejemplo.com", password="x", is_staff=True
        )
        self.client.force_authenticate(self.admin)
        self.zona_a = Zona.objects.create(user=self.admin, name="Newsletter A")
        self.zona_b = Zona.objects.create(user=self.admin, name="Newsletter B")

        self.lista_a = SubscriberList.objects.create(
            user=self.admin, zona=self.zona_a, name="Grupo A"
        )
        self.lista_b = SubscriberList.objects.create(
            user=self.admin, zona=self.zona_b, name="Grupo B"
        )
        Subscriber.objects.create(list=self.lista_a, email="a@ejemplo.com")
        Subscriber.objects.create(list=self.lista_b, email="b@ejemplo.com")

        Campaign.objects.create(
            user=self.admin, zona=self.zona_a, name="Campaña A",
            subject="A", html_content="<p>a</p>",
        )
        Campaign.objects.create(
            user=self.admin, zona=self.zona_b, name="Campaña B",
            subject="B", html_content="<p>b</p>",
        )

    def test_grupos_filtrados_por_zona(self):
        resp = self.client.get(f"/api/subscribers/groups/?zona={self.zona_a.pk}")
        nombres = [g["name"] for g in resultados(resp)]
        self.assertEqual(nombres, ["Grupo A"])

    def test_suscriptores_filtrados_por_zona(self):
        resp = self.client.get(f"/api/subscribers/all/?zona={self.zona_b.pk}")
        emails = [s["email"] for s in resultados(resp)]
        self.assertEqual(emails, ["b@ejemplo.com"])

    def test_campanas_filtradas_por_zona(self):
        resp = self.client.get(f"/api/campaigns/?zona={self.zona_a.pk}")
        nombres = [c["name"] for c in resultados(resp)]
        self.assertEqual(nombres, ["Campaña A"])

    def test_una_zona_ajena_no_expone_datos(self):
        """Pedir la zona de otro propietario cae en la propia, no en la ajena."""
        otro = User.objects.create_user(
            username="otro", email="otro@ejemplo.com", password="x"
        )
        zona_ajena = Zona.objects.create(user=otro, name="Ajena")
        lista_ajena = SubscriberList.objects.create(
            user=otro, zona=zona_ajena, name="Grupo ajeno"
        )
        Subscriber.objects.create(list=lista_ajena, email="ajeno@ejemplo.com")

        resp = self.client.get(f"/api/subscribers/all/?zona={zona_ajena.pk}")
        emails = [s["email"] for s in resultados(resp)]
        self.assertNotIn("ajeno@ejemplo.com", emails)

    def test_la_campana_nueva_hereda_el_remitente_de_la_zona(self):
        self.zona_a.from_name = "Nacho"
        self.zona_a.from_email = "yo@nachogarciaegea.com"
        self.zona_a.save()

        resp = self.client.post(
            f"/api/campaigns/?zona={self.zona_a.pk}",
            {"name": "Nueva", "subject": "s", "html_content": "<p>x</p>"},
            format="json",
        )
        self.assertEqual(resp.status_code, 201)
        creada = Campaign.objects.get(name="Nueva")
        self.assertEqual(creada.zona, self.zona_a)
        self.assertEqual(creada.from_email, "yo@nachogarciaegea.com")

    def test_el_grupo_nuevo_entra_en_la_zona_activa(self):
        resp = self.client.post(
            f"/api/subscribers/groups/?zona={self.zona_b.pk}",
            {"name": "Grupo nuevo"},
            format="json",
        )
        self.assertEqual(resp.status_code, 201)
        creado = SubscriberList.objects.get(name="Grupo nuevo")
        self.assertEqual(creado.zona, self.zona_b)
