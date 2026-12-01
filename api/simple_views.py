from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from django.db.models import Prefetch, ProtectedError, Q
from django.http import JsonResponse
from tenants.models import Tenant
from centers.models import Program, Course, DirectorEdicion, Enrollment, Entrenador, Persona
from tenants.serializers import TenantSerializer
from centers.serializers import (
    AsignarDirectorSerializer, CourseSerializer, DirectorEdicionSerializer,
    EnrollmentSerializer, EntrenadorSerializer, PersonaSerializer, ProgramSerializer,
)
from .centro import CentroViewSet, PermisoTenant, Rol


@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def api_root(request):
    """
    Vista raíz de la API
    """
    return JsonResponse({
        'message': 'API de Centros de Transformación',
        'endpoints': {
            'login': '/api/auth/login/',
            'logout': '/api/auth/logout/',
            'me': '/api/auth/me/',
            'tenants': '/api/tenants/',
            'programs': '/api/programs/',
            'courses': '/api/courses/',
            'enrollments': '/api/enrollments/',
            'entrenadores': '/api/entrenadores/',
            'personas': '/api/personas/',
        }
    })


class SimpleTenantViewSet(viewsets.ModelViewSet):
    """Centros: el superadmin ve todos; los demás, solo aquellos donde tienen membresía activa."""
    queryset = Tenant.objects.all()
    serializer_class = TenantSerializer
    permission_classes = [permissions.IsAuthenticated, PermisoTenant]

    def get_queryset(self):
        user = self.request.user
        if user.es_superadmin:
            return Tenant.objects.all()
        return Tenant.objects.filter(
            is_active=True,
            membresias__user=user,
            membresias__is_active=True,
        ).distinct()


class SimpleProgramViewSet(CentroViewSet):
    """Programas del centro. Los gestiona el administrador del centro."""
    queryset = Program.objects.all()
    serializer_class = ProgramSerializer


class SimpleCourseViewSet(CentroViewSet):
    """Ediciones del centro. Las gestiona el administrador del centro."""
    queryset = Course.objects.select_related('program').prefetch_related('directores__entrenador')
    serializer_class = CourseSerializer

    @action(detail=True, methods=['post', 'delete'])
    def director(self, request, pk=None):
        """POST asigna o cambia el director; DELETE deja la edición sin director."""
        edicion = self.get_object()
        if request.method == 'DELETE':
            DirectorEdicion.quitar(edicion)
            return Response(status=status.HTTP_204_NO_CONTENT)

        entrada = AsignarDirectorSerializer(data=request.data, context=self.get_serializer_context())
        entrada.is_valid(raise_exception=True)
        periodo = DirectorEdicion.asignar(edicion, entrada.validated_data['entrenador'], request.user)
        return Response(DirectorEdicionSerializer(periodo).data)

    @action(detail=True, methods=['get'])
    def directores(self, request, pk=None):
        """Historial de directores de la edición, del más reciente al más antiguo."""
        edicion = self.get_object()
        historial = edicion.directores.select_related('entrenador', 'asignado_por')
        return Response(DirectorEdicionSerializer(historial, many=True).data)


class EntrenadorViewSet(CentroViewSet):
    """Directorio de entrenadores del centro. Lo gestiona el administrador del centro."""
    queryset = Entrenador.objects.all()
    serializer_class = EntrenadorSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.query_params.get('activos') in ('1', 'true'):
            queryset = queryset.filter(activo=True)
        return queryset

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError:
            raise ValidationError(
                {'detail': 'Este entrenador ya dirigió ediciones. Desactívalo en lugar de eliminarlo.'}
            )


class SimpleEnrollmentViewSet(CentroViewSet):
    """Inscripciones del centro. Las gestionan el administrador y registro."""
    queryset = Enrollment.objects.select_related('student', 'course').prefetch_related('student__personas')
    serializer_class = EnrollmentSerializer
    roles_escritura = (Rol.ADMIN_CENTRO, Rol.REGISTRO)


class PersonaViewSet(CentroViewSet):
    """Fichas de las personas del centro. Las mantienen el administrador y registro.

    No se eliminan: la persona se conserva aunque deje de inscribirse.
    """
    queryset = Persona.objects.select_related('user').prefetch_related(
        Prefetch('user__enrollments', queryset=Enrollment.objects.select_related('course__program')),
    )
    serializer_class = PersonaSerializer
    roles_escritura = (Rol.ADMIN_CENTRO, Rol.REGISTRO)
    http_method_names = ['get', 'post', 'patch', 'head', 'options']

    def get_queryset(self):
        queryset = super().get_queryset()
        texto = self.request.query_params.get('q', '').strip()
        if texto:
            queryset = queryset.filter(
                Q(user__first_name__icontains=texto) | Q(user__last_name__icontains=texto)
                | Q(user__email__icontains=texto) | Q(celular__icontains=texto)
                | Q(documento__icontains=texto) | Q(angel_nombre__icontains=texto)
            )
        return queryset
