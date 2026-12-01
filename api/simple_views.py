from rest_framework import viewsets, permissions
from rest_framework.decorators import api_view, permission_classes
from django.http import JsonResponse
from tenants.models import Tenant
from centers.models import Program, Course, Enrollment
from tenants.serializers import TenantSerializer
from centers.serializers import ProgramSerializer, CourseSerializer, EnrollmentSerializer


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
    """
    ViewSet simple para tenants
    """
    queryset = Tenant.objects.all()
    serializer_class = TenantSerializer
    permission_classes = [permissions.AllowAny]


class SimpleProgramViewSet(viewsets.ModelViewSet):
    """
    ViewSet simple para programas
    """
    queryset = Program.objects.all()
    serializer_class = ProgramSerializer
    permission_classes = [permissions.AllowAny]


class SimpleCourseViewSet(viewsets.ModelViewSet):
    """
    ViewSet simple para cursos
    """
    queryset = Course.objects.all()
    serializer_class = CourseSerializer
    permission_classes = [permissions.AllowAny]


class SimpleEnrollmentViewSet(viewsets.ModelViewSet):
    """
    ViewSet simple para inscripciones
    """
    queryset = Enrollment.objects.all()
    serializer_class = EnrollmentSerializer
    permission_classes = [permissions.AllowAny]
