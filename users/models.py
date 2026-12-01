import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    """Custom user model with additional fields for transformation centers."""

    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, blank=True)
    birth_date = models.DateField(null=True, blank=True)
    address = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username', 'first_name', 'last_name']
    
    class Meta:
        verbose_name = 'Usuario'
        verbose_name_plural = 'Usuarios'
    
    def __str__(self):
        return f"{self.get_full_name()} ({self.email})"
    
    def get_full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def es_superadmin(self):
        return self.is_active and self.is_superuser

    def roles_en(self, tenant):
        """Roles activos del usuario en un centro."""
        if tenant is None:
            return set()
        return set(
            self.membresias.filter(tenant=tenant, is_active=True).values_list('role', flat=True)
        )

    def tiene_rol(self, tenant, *roles):
        """Indica si el usuario tiene alguno de los roles en el centro."""
        return bool(self.roles_en(tenant) & set(roles))


class TokenSesion(models.Model):
    """Token de acceso a la API. Vence tras un periodo sin uso.

    Solo se guarda el hash del token: la clave en claro se entrega una vez al iniciar sesión.
    """

    digest = models.CharField(max_length=64, unique=True, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='tokens_sesion',
        verbose_name='Usuario',
    )
    created = models.DateTimeField(auto_now_add=True, verbose_name='Creado')
    last_used = models.DateTimeField(default=timezone.now, verbose_name='Último uso')

    class Meta:
        verbose_name = 'Sesión de API'
        verbose_name_plural = 'Sesiones de API'
        ordering = ['-last_used']

    def __str__(self):
        return f'{self.user} · {self.last_used:%Y-%m-%d %H:%M}'

    @staticmethod
    def digerir(clave):
        return hashlib.sha256(clave.encode()).hexdigest()

    @classmethod
    def crear(cls, user):
        """Crea un token y devuelve (token, clave en claro)."""
        clave = secrets.token_hex(20)
        return cls.objects.create(user=user, digest=cls.digerir(clave)), clave

    @staticmethod
    def limite_inactividad():
        return timedelta(seconds=settings.TOKEN_INACTIVIDAD_SEGUNDOS)

    def expirado(self, ahora=None):
        return (ahora or timezone.now()) - self.last_used > self.limite_inactividad()

    @classmethod
    def borrar_expirados(cls, user):
        cls.objects.filter(user=user, last_used__lt=timezone.now() - cls.limite_inactividad()).delete()
