from django.utils import timezone
from rest_framework import exceptions
from rest_framework.authentication import TokenAuthentication

from .models import TokenSesion


class TokenInactividadAuthentication(TokenAuthentication):
    """Autenticación por `Authorization: Token <clave>` que vence por inactividad."""

    def authenticate_credentials(self, key):
        try:
            token = TokenSesion.objects.select_related('user').get(digest=TokenSesion.digerir(key))
        except TokenSesion.DoesNotExist:
            raise exceptions.AuthenticationFailed('Token inválido.')

        if not token.user.is_active:
            raise exceptions.AuthenticationFailed('Usuario inactivo.')

        ahora = timezone.now()
        if token.expirado(ahora):
            token.delete()
            raise exceptions.AuthenticationFailed('La sesión expiró por inactividad.')

        TokenSesion.objects.filter(pk=token.pk).update(last_used=ahora)
        return token.user, token
