from django.http import Http404
from django.utils.deprecation import MiddlewareMixin
from .models import Tenant


class TenantMiddleware(MiddlewareMixin):
    """Middleware para manejar multi-tenancy basado en subdominios"""
    
    def process_request(self, request):
        # Obtener el subdominio de la request
        host = request.get_host().split(':')[0]  # Remover puerto si existe
        
        # Si es localhost o 127.0.0.1, usar tenant por defecto para desarrollo
        if host in ['localhost', '127.0.0.1']:
            try:
                request.tenant = Tenant.objects.first()
            except Tenant.DoesNotExist:
                request.tenant = None
            return
        
        # Extraer subdominio
        parts = host.split('.')
        if len(parts) >= 3:  # subdomain.domain.com
            subdomain = parts[0]
        elif len(parts) == 2:  # domain.com
            subdomain = 'www'
        else:
            subdomain = 'www'
        
        # Buscar tenant por subdominio
        try:
            request.tenant = Tenant.objects.get(slug=subdomain, is_active=True)
        except Tenant.DoesNotExist:
            # Si no existe el tenant, mostrar página de registro
            if subdomain == 'www' or subdomain == 'app':
                request.tenant = None  # Página principal
            else:
                raise Http404("Centro no encontrado")
    
    def process_view(self, request, view_func, view_args, view_kwargs):
        # Agregar tenant al contexto de la vista solo para vistas personalizadas
        # No agregar tenant a las vistas del admin de Django
        if hasattr(request, 'tenant') and not request.path.startswith('/admin/'):
            view_kwargs['tenant'] = request.tenant
