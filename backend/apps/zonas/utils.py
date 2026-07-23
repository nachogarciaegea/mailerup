"""Resolución de la zona activa en las peticiones de la API.

El propietario de los datos se sigue resolviendo con `get_admin_user()` (el
modelo de inquilino compartido no cambia); las zonas añaden encima la
separación por proyecto de newsletter.
"""


def get_owner(request):
    """Propietario de los datos: el admin compartido o el propio usuario."""
    from apps.accounts.serializers import get_admin_user

    return get_admin_user() or request.user


def get_or_create_default_zona(owner):
    """Primera zona del propietario; la crea si todavía no tiene ninguna.

    Hereda el remitente y el pie del usuario para que una instalación que
    venía de antes de las zonas siga enviando exactamente igual.
    """
    from apps.zonas.models import Zona

    zona = Zona.objects.filter(user=owner).order_by("created_at").first()
    if zona:
        return zona
    return Zona.objects.create(
        user=owner,
        name=(getattr(owner, "from_name", "") or "").strip() or "Mi newsletter",
        slug="zona-por-defecto",
        from_name=getattr(owner, "from_name", "") or "",
        from_email=getattr(owner, "from_email", "") or "",
        footer_company=getattr(owner, "footer_company", "") or "",
        footer_address=getattr(owner, "footer_address", "") or "",
    )


def get_zona_activa(request, owner=None):
    """Zona sobre la que opera la petición.

    Usa el parámetro `?zona=<id>` si apunta a una zona del propietario; si no
    se indica (o no es suya, lo que evita IDOR entre propietarios) cae en la
    zona por defecto.
    """
    from apps.zonas.models import Zona

    owner = owner or get_owner(request)
    zona_id = request.query_params.get("zona") if hasattr(request, "query_params") else None
    if not zona_id:
        zona_id = request.GET.get("zona") if hasattr(request, "GET") else None

    if zona_id:
        zona = Zona.objects.filter(pk=zona_id, user=owner).first()
        if zona:
            return zona
    return get_or_create_default_zona(owner)
