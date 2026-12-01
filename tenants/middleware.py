from django.utils.deprecation import MiddlewareMixin
from .models import Tenant


class TenantMiddleware(MiddlewareMixin):
    """Resuelve el centro de la petición a partir del encabezado `X-Centro` (slug).

    Deja en la request:
    - `centro_solicitado`: el slug recibido, o None si no llegó el encabezado.
    - `tenant`: el centro activo con ese slug, o None si no existe.

    Aquí no se valida la membresía: el usuario de la API se autentica después,
    en la vista (ver `api.centro.CentroViewSet`).
    """

    HEADER = 'HTTP_X_CENTRO'

    def process_request(self, request):
        slug = request.META.get(self.HEADER, '').strip()
        request.centro_solicitado = slug or None
        request.tenant = Tenant.objects.filter(slug=slug, is_active=True).first() if slug else None
