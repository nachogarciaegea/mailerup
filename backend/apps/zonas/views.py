from rest_framework import viewsets
from rest_framework.response import Response

from .models import Zona
from .serializers import ZonaSerializer
from .utils import get_or_create_default_zona, get_owner


class ZonaViewSet(viewsets.ModelViewSet):
    """CRUD de zonas (proyectos de newsletter) del propietario.

    Hereda el permiso por defecto del proyecto (`IsAuthenticated`), así que no
    expone nada sin autenticar.
    """

    serializer_class = ZonaSerializer

    def get_queryset(self):
        return Zona.objects.filter(user=get_owner(self.request))

    def list(self, request, *args, **kwargs):
        # Una instalación recién actualizada puede no tener zonas todavía:
        # garantizamos que siempre haya al menos la de por defecto.
        owner = get_owner(request)
        if not Zona.objects.filter(user=owner).exists():
            get_or_create_default_zona(owner)
        return super().list(request, *args, **kwargs)

    def perform_create(self, serializer):
        serializer.save(user=get_owner(self.request))

    def destroy(self, request, *args, **kwargs):
        """No se permite quedarse sin ninguna zona."""
        owner = get_owner(request)
        if Zona.objects.filter(user=owner).count() <= 1:
            return Response(
                {"detail": "No puedes eliminar la única zona."}, status=400
            )
        return super().destroy(request, *args, **kwargs)
