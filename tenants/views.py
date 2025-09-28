from rest_framework import viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Tenant
from .serializers import TenantSerializer


class TenantViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestionar tenants (centros de transformación)
    """
    queryset = Tenant.objects.all()
    serializer_class = TenantSerializer
    permission_classes = [permissions.AllowAny]  # Permitir acceso público para desarrollo
    
    @action(detail=False, methods=['get'])
    def active(self, request):
        """
        Obtener solo los tenants activos
        """
        active_tenants = self.queryset.filter(is_active=True)
        serializer = self.get_serializer(active_tenants, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def programs(self, request, pk=None):
        """
        Obtener programas de un tenant específico
        """
        tenant = self.get_object()
        programs = tenant.programs.all()
        from centers.serializers import ProgramSerializer
        serializer = ProgramSerializer(programs, many=True)
        return Response(serializer.data)
