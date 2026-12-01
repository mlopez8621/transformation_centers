from rest_framework import viewsets, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from django.contrib.auth import get_user_model
from django.http import JsonResponse
from tenants.models import Tenant
from centers.models import Program, Course, Enrollment
from tenants.serializers import TenantSerializer
from centers.serializers import ProgramSerializer, CourseSerializer, EnrollmentSerializer


@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def admin_login(request):
    """Inicio de sesión del panel de administración del frontend."""
    identifier = (request.data.get('username') or request.data.get('email') or '').strip()
    password = request.data.get('password') or ''
    User = get_user_model()
    user = (
        User.objects.filter(email__iexact=identifier).first()
        or User.objects.filter(username__iexact=identifier).first()
    )
    is_admin = bool(user and (user.is_staff or user.is_superuser or user.role == 'admin'))
    if user is None or not user.check_password(password) or not is_admin:
        return Response({'error': 'Credenciales incorrectas'}, status=status.HTTP_401_UNAUTHORIZED)
    return Response({
        'ok': True,
        'email': user.email,
        'username': user.username,
        'role': user.role,
    })


@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def api_root(request):
    """
    Vista raíz de la API
    """
    return JsonResponse({
        'message': 'API de Centros de Transformación',
        'endpoints': {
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
