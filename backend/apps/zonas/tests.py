from django.contrib.auth import get_user_model
from django.db.utils import IntegrityError
from django.test import TestCase

from apps.campaigns.models import Campaign
from apps.subscribers.models import Subscriber, SubscriberList
from apps.zonas.models import Zona

User = get_user_model()


class ZonaModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="owner", email="owner@ejemplo.com", password="x"
        )

    def test_genera_slug_a_partir_del_nombre(self):
        zona = Zona.objects.create(user=self.user, name="Nacho García Egea")
        self.assertEqual(zona.slug, "nacho-garcia-egea")

    def test_respeta_el_slug_indicado(self):
        zona = Zona.objects.create(user=self.user, name="0xTHUG", slug="tienda")
        self.assertEqual(zona.slug, "tienda")

    def test_slug_unico_por_usuario(self):
        Zona.objects.create(user=self.user, name="Primera", slug="repetido")
        with self.assertRaises(IntegrityError):
            Zona.objects.create(user=self.user, name="Segunda", slug="repetido")

    def test_dos_usuarios_pueden_repetir_slug(self):
        otro = User.objects.create_user(
            username="otro", email="otro@ejemplo.com", password="x"
        )
        Zona.objects.create(user=self.user, name="Marca", slug="marca")
        # No debe lanzar: la unicidad es por usuario, no global.
        Zona.objects.create(user=otro, name="Marca", slug="marca")
        self.assertEqual(Zona.objects.filter(slug="marca").count(), 2)


class AislamientoPorZonaTests(TestCase):
    """Los datos de una zona no deben aparecer al consultar otra."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="owner", email="owner@ejemplo.com", password="x"
        )
        self.zona_a = Zona.objects.create(
            user=self.user, name="Newsletter A", from_email="a@ejemplo.com"
        )
        self.zona_b = Zona.objects.create(
            user=self.user, name="Newsletter B", from_email="b@ejemplo.com"
        )

    def test_los_grupos_quedan_separados_por_zona(self):
        lista_a = SubscriberList.objects.create(
            user=self.user, zona=self.zona_a, name="Grupo A"
        )
        SubscriberList.objects.create(user=self.user, zona=self.zona_b, name="Grupo B")

        grupos_a = SubscriberList.objects.filter(zona=self.zona_a)
        self.assertEqual(list(grupos_a), [lista_a])

    def test_los_suscriptores_no_se_mezclan_entre_zonas(self):
        lista_a = SubscriberList.objects.create(
            user=self.user, zona=self.zona_a, name="Grupo A"
        )
        lista_b = SubscriberList.objects.create(
            user=self.user, zona=self.zona_b, name="Grupo B"
        )
        Subscriber.objects.create(list=lista_a, email="uno@ejemplo.com")
        Subscriber.objects.create(list=lista_b, email="dos@ejemplo.com")

        emails_a = Subscriber.objects.filter(list__zona=self.zona_a).values_list(
            "email", flat=True
        )
        self.assertEqual(list(emails_a), ["uno@ejemplo.com"])

    def test_las_campanas_quedan_separadas_por_zona(self):
        Campaign.objects.create(
            user=self.user, zona=self.zona_a, name="Campaña A", subject="A",
            html_content="<p>a</p>",
        )
        Campaign.objects.create(
            user=self.user, zona=self.zona_b, name="Campaña B", subject="B",
            html_content="<p>b</p>",
        )
        self.assertEqual(Campaign.objects.filter(zona=self.zona_a).count(), 1)
        self.assertEqual(Campaign.objects.filter(zona=self.zona_b).count(), 1)

    def test_borrar_la_zona_arrastra_sus_datos(self):
        SubscriberList.objects.create(user=self.user, zona=self.zona_a, name="Grupo A")
        Campaign.objects.create(
            user=self.user, zona=self.zona_a, name="Campaña A", subject="A",
            html_content="<p>a</p>",
        )
        self.zona_a.delete()

        self.assertEqual(SubscriberList.objects.count(), 0)
        self.assertEqual(Campaign.objects.count(), 0)


class MigracionDatosExistentesTests(TestCase):
    """La zona nullable permite convivir con datos anteriores a las zonas."""

    def test_los_datos_sin_zona_siguen_siendo_validos(self):
        user = User.objects.create_user(
            username="legacy", email="legacy@ejemplo.com", password="x"
        )
        lista = SubscriberList.objects.create(user=user, name="Grupo heredado")
        campana = Campaign.objects.create(
            user=user, name="Campaña heredada", subject="s", html_content="<p>x</p>"
        )
        self.assertIsNone(lista.zona)
        self.assertIsNone(campana.zona)
