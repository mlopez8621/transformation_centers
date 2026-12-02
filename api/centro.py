from django.db.models import ProtectedError
from rest_framework import exceptions, permissions, viewsets

from tenants.models import Membresia

Rol = Membresia.Rol
ACOMPANANTES = Membresia.ACOMPANANTES
OFICINA = Membresia.OFICINA


class CentroViewSet(viewsets.ModelViewSet):
    """ViewSet de datos que pertenecen a un centro.

    El centro llega en el encabezado `X-Centro` (slug) y el usuario debe tener
    en él alguno de los roles permitidos. El superadmin entra a cualquier centro
    y, solo para consultar, puede omitir el encabezado y ver todos los centros.
    """

    permission_classes = [permissions.IsAuthenticated]
    roles_lectura = (Rol.ADMIN_CENTRO, *OFICINA, *ACOMPANANTES)
    roles_escritura = (Rol.ADMIN_CENTRO,)
    # Roles para acciones puntuales que no siguen la regla de lectura/escritura.
    roles_por_accion = {}
    centro = None

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        self.centro = self.resolver_centro(request)

    def resolver_centro(self, request):
        user = request.user
        lectura = request.method in permissions.SAFE_METHODS

        if getattr(request, 'centro_solicitado', None) is None:
            if user.es_superadmin and lectura:
                return None
            raise exceptions.ValidationError({'detail': 'Indica el centro en el encabezado X-Centro.'})

        centro = request.tenant
        if centro is None:
            raise exceptions.NotFound('Centro no encontrado.')
        if user.es_superadmin:
            return centro

        roles = user.roles_en(centro)
        if not roles:
            raise exceptions.NotFound('Centro no encontrado.')
        permitidos = self.roles_por_accion.get(self.action) or (self.roles_lectura if lectura else self.roles_escritura)
        if not roles & set(permitidos):
            raise exceptions.PermissionDenied('Tu rol no permite esta acción en este centro.')
        return centro

    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset if self.centro is None else queryset.filter(tenant=self.centro)

    def get_serializer_context(self):
        return {**super().get_serializer_context(), 'centro': self.centro}

    def perform_create(self, serializer):
        serializer.save(tenant=self.centro)

    mensaje_protegido = 'No se puede eliminar porque tiene registros asociados.'

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError:
            raise exceptions.ValidationError({'detail': self.mensaje_protegido})


class PermisoTenant(permissions.BasePermission):
    """Crear o borrar centros es del superadmin; editarlos, también del administrador del centro."""

    def has_permission(self, request, view):
        if view.action in ('create', 'destroy'):
            return request.user.es_superadmin
        return True

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS or request.user.es_superadmin:
            return True
        return request.user.tiene_rol(obj, Rol.ADMIN_CENTRO)
