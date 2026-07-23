from django.conf import settings
from django.db import models
from django.utils.text import slugify


class Zona(models.Model):
    """Proyecto de newsletter independiente dentro de la misma instalación.

    Permite que un mismo owner gestione varias marcas (cada una con su
    remitente, sus suscriptores y sus campañas) sin mezclarlas. El transporte
    SMTP sigue siendo global: lo que cambia por zona es la identidad del
    remitente y el pie de correo, no las credenciales de envío.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="zonas"
    )
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, blank=True)
    description = models.TextField(blank=True)

    # Identidad del remitente. Son los valores por defecto al crear una
    # campaña en esta zona; la campaña sigue pudiendo sobreescribirlos.
    from_name = models.CharField(max_length=150, blank=True, default="")
    from_email = models.EmailField(blank=True, default="")
    reply_to = models.EmailField(blank=True, default="")

    # Pie legal, por marca (equivalente a los footer_* del usuario).
    footer_company = models.CharField(max_length=200, blank=True, default="")
    footer_address = models.CharField(max_length=300, blank=True, default="")

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "slug"], name="zona_slug_unico_por_usuario"
            )
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)[:200] or "zona"
        super().save(*args, **kwargs)
