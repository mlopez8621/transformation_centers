from rest_framework import status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from tenants.models import Membresia, Tenant
from tenants.serializers import TenantSerializer
import re

User = get_user_model()


@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def register_center(request):
    """
    Endpoint para registrar un nuevo centro de transformación
    """
    try:
        data = request.data
        
        # Validar datos requeridos
        required_fields = [
            'name', 'slug', 'description', 'email', 'phone',
            'address', 'city', 'admin_name', 'admin_email', 'admin_phone',
            'admin_password',
        ]
        
        for field in required_fields:
            if not data.get(field):
                return Response(
                    {'error': f'El campo {field} es requerido'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        # Validar formato del slug
        if not re.match(r'^[a-z0-9-]+$', data['slug']):
            return Response(
                {'error': 'El slug solo puede contener letras minúsculas, números y guiones'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Verificar si el slug ya existe
        if Tenant.objects.filter(slug=data['slug']).exists():
            return Response(
                {'error': 'Ya existe un centro con este slug'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Verificar si el email del centro ya existe
        if Tenant.objects.filter(email=data['email']).exists():
            return Response(
                {'error': 'Ya existe un centro con este email'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Verificar si el email del administrador ya existe
        if User.objects.filter(email__iexact=data['admin_email']).exists():
            return Response(
                {'error': 'Ya existe un usuario con este email'},
                status=status.HTTP_400_BAD_REQUEST
            )

        nombres = data['admin_name'].split()
        admin_user = User(
            username=data['admin_email'],
            email=data['admin_email'],
            first_name=nombres[0] if nombres else '',
            last_name=' '.join(nombres[1:]),
            phone=data['admin_phone'],
        )
        try:
            validate_password(data['admin_password'], user=admin_user)
        except ValidationError as error:
            return Response(
                {'error': ' '.join(error.messages)},
                status=status.HTTP_400_BAD_REQUEST
            )
        admin_user.set_password(data['admin_password'])

        with transaction.atomic():
            admin_user.save()

            # Crear el centro
            center_data = {
                'name': data['name'],
                'slug': data['slug'],
                'description': data['description'],
                'email': data['email'],
                'phone': data['phone'],
                'address': data['address'],
                'city': data['city'],
                'admin': admin_user,
                'is_active': True
            }

            center = Tenant.objects.create(**center_data)
            Membresia.objects.create(
                tenant=center,
                user=admin_user,
                role=Membresia.Rol.ADMIN_CENTRO,
            )
        
        # Serializar y devolver el centro creado
        serializer = TenantSerializer(center)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        return Response(
            {'error': f'Error interno del servidor: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def check_slug_availability(request):
    """
    Endpoint para verificar si un slug está disponible
    """
    slug = request.GET.get('slug')
    if not slug:
        return Response(
            {'error': 'El parámetro slug es requerido'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Validar formato del slug
    if not re.match(r'^[a-z0-9-]+$', slug):
        return Response(
            {'error': 'El slug solo puede contener letras minúsculas, números y guiones'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Verificar disponibilidad
    is_available = not Tenant.objects.filter(slug=slug).exists()
    
    return Response({
        'slug': slug,
        'available': is_available
    })
