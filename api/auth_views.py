from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.models import update_last_login
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from users.models import TokenSesion

User = get_user_model()


def datos_sesion(user):
    membresias = (
        user.membresias.filter(is_active=True, tenant__is_active=True)
        .select_related('tenant')
        .order_by('tenant__name', 'role')
    )
    return {
        'usuario': {
            'id': user.id,
            'email': user.email,
            'nombre': user.get_full_name(),
            'es_superadmin': user.es_superadmin,
        },
        'membresias': [
            {
                'centro_id': str(m.tenant_id),
                'centro_slug': m.tenant.slug,
                'centro_nombre': m.tenant.name,
                'rol': m.role,
            }
            for m in membresias
        ],
        'inactividad_segundos': settings.TOKEN_INACTIVIDAD_SEGUNDOS,
    }


class LoginView(APIView):
    """Recibe correo y contraseña y devuelve un token con las membresías del usuario."""

    authentication_classes = []
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'login'

    def post(self, request):
        email = (request.data.get('email') or '').strip()
        password = request.data.get('password') or ''
        if not email or not password:
            return Response(
                {'error': 'Indica tu correo y tu contraseña.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        registrado = User.objects.filter(email__iexact=email).first()
        user = registrado and authenticate(request, username=registrado.email, password=password)
        if not user:
            return Response(
                {'error': 'Correo o contraseña incorrectos.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        datos = datos_sesion(user)
        if not datos['usuario']['es_superadmin'] and not datos['membresias']:
            return Response(
                {'error': 'Tu usuario no tiene acceso a ningún centro.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        TokenSesion.borrar_expirados(user)
        _, clave = TokenSesion.crear(user)
        update_last_login(None, user)
        return Response({'token': clave, **datos})


class LogoutView(APIView):
    """Invalida el token con el que se hizo la petición."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        if isinstance(request.auth, TokenSesion):
            request.auth.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class CambiarClaveView(APIView):
    """Cambia la contraseña propia. Cierra las demás sesiones y conserva la actual."""

    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'login'

    def post(self, request):
        actual = request.data.get('actual') or ''
        nueva = request.data.get('nueva') or ''
        user = request.user
        if not user.check_password(actual):
            return Response({'actual': ['La contraseña actual no es correcta.']}, status=status.HTTP_400_BAD_REQUEST)
        try:
            validate_password(nueva, user)
        except ValidationError as error:
            return Response({'nueva': list(error.messages)}, status=status.HTTP_400_BAD_REQUEST)
        user.set_password(nueva)
        user.save(update_fields=['password'])
        otras = TokenSesion.objects.filter(user=user)
        if isinstance(request.auth, TokenSesion):
            otras = otras.exclude(pk=request.auth.pk)
        otras.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    """Datos del usuario autenticado y sus membresías activas."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(datos_sesion(request.user))
