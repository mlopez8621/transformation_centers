from rest_framework import viewsets, permissions
from rest_framework.decorators import api_view, permission_classes
from django.http import JsonResponse
from tenants.models import Tenant
from centers.models import Program, Course, Enrollment
from tenants.serializers import TenantSerializer
from centers.serializers import ProgramSerializer, CourseSerializer, EnrollmentSerializer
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
    queryset = Course.objects.select_related('program')
    serializer_class = CourseSerializer


class SimpleEnrollmentViewSet(CentroViewSet):
    """Inscripciones del centro. Las gestionan el administrador y registro."""
    queryset = Enrollment.objects.select_related('student', 'course')
    serializer_class = EnrollmentSerializer
    roles_escritura = (Rol.ADMIN_CENTRO, Rol.REGISTRO)
