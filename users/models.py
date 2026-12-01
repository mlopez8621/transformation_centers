from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user model with additional fields for transformation centers."""
    
    ROLE_CHOICES = [
        ('admin', 'Administrador'),
        ('manager', 'Gestor'),
        ('coordinator', 'Coordinador'),
        ('instructor', 'Instructor'),
        ('student', 'Estudiante'),
    ]
    
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='student')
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
