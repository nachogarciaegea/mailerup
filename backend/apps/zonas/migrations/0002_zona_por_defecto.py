"""Crea una zona por defecto y le asigna los datos ya existentes.

Antes de las zonas, una instalación equivalía a una única newsletter. Al
actualizar, todo lo que ya había (grupos, campañas, formularios y
automatizaciones) pasa a una zona inicial por propietario, de modo que la app
se comporta exactamente igual que antes del cambio.
"""
from django.db import migrations


def crear_zona_por_defecto(apps, schema_editor):
    Zona = apps.get_model("zonas", "Zona")
    SubscriberList = apps.get_model("subscribers", "SubscriberList")
    Campaign = apps.get_model("campaigns", "Campaign")
    Automation = apps.get_model("automations", "Automation")
    SubscriptionForm = apps.get_model("subscription_forms", "SubscriptionForm")

    modelos = (SubscriberList, Campaign, Automation, SubscriptionForm)

    # Propietarios que tienen algún dato sin zona asignada.
    ids_usuarios = set()
    for modelo in modelos:
        ids_usuarios.update(
            modelo.objects.filter(zona__isnull=True)
            .values_list("user_id", flat=True)
            .distinct()
        )

    for user_id in ids_usuarios:
        User = apps.get_model("accounts", "User")
        usuario = User.objects.filter(pk=user_id).first()
        if usuario is None:
            continue

        nombre = (getattr(usuario, "from_name", "") or "").strip() or "Mi newsletter"
        zona = Zona.objects.create(
            user_id=user_id,
            name=nombre,
            slug="zona-por-defecto",
            from_name=getattr(usuario, "from_name", "") or "",
            from_email=getattr(usuario, "from_email", "") or "",
            footer_company=getattr(usuario, "footer_company", "") or "",
            footer_address=getattr(usuario, "footer_address", "") or "",
        )
        for modelo in modelos:
            modelo.objects.filter(user_id=user_id, zona__isnull=True).update(zona=zona)


def deshacer(apps, schema_editor):
    """Desasigna la zona y borra las creadas por esta migración."""
    Zona = apps.get_model("zonas", "Zona")
    for etiqueta, nombre in (
        ("subscribers", "SubscriberList"),
        ("campaigns", "Campaign"),
        ("automations", "Automation"),
        ("subscription_forms", "SubscriptionForm"),
    ):
        apps.get_model(etiqueta, nombre).objects.filter(
            zona__slug="zona-por-defecto"
        ).update(zona=None)
    Zona.objects.filter(slug="zona-por-defecto").delete()


class Migration(migrations.Migration):

    dependencies = [
        ("zonas", "0001_initial"),
        ("subscribers", "0003_subscriberlist_zona"),
        ("campaigns", "0009_campaign_zona"),
        ("automations", "0003_automation_zona"),
        ("subscription_forms", "0003_subscriptionform_zona"),
    ]

    operations = [
        migrations.RunPython(crear_zona_por_defecto, deshacer),
    ]
