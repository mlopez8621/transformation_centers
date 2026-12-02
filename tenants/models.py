from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import RegexValidator
import uuid

User = get_user_model()


class Tenant(models.Model):
    """Modelo para centros de transformación (tenants)"""
    
    SUBSCRIPTION_PLANS = [
        ('basic', 'Plan Básico'),
        ('premium', 'Plan Premium'),
        ('enterprise', 'Plan Enterprise'),
    ]
    
    STATUS_CHOICES = [
        ('active', 'Activo'),
        ('suspended', 'Suspendido'),
        ('trial', 'Prueba'),
        ('cancelled', 'Cancelado'),
    ]
    
    # Identificación única
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, verbose_name='Nombre del Centro')
    slug = models.SlugField(
        unique=True, 
        validators=[RegexValidator(
            regex=r'^[a-z0-9-]+$',
            message='Solo se permiten letras minúsculas, números y guiones'
        )],
        verbose_name='Identificador único'
    )
    
    # Información del centro
    description = models.TextField(verbose_name='Descripción')
    logo = models.ImageField(upload_to='tenants/logos/', blank=True, null=True, verbose_name='Logo')
    website = models.URLField(blank=True, verbose_name='Sitio Web')
    phone = models.CharField(max_length=20, verbose_name='Teléfono')
    email = models.EmailField(verbose_name='Email de contacto')
    address = models.TextField(verbose_name='Dirección')
    city = models.CharField(max_length=100, verbose_name='Ciudad')
    country = models.CharField(max_length=100, default='Colombia', verbose_name='País')
    
    # Configuración de marca
    primary_color = models.CharField(max_length=7, default='#3B82F6', verbose_name='Color Primario')
    secondary_color = models.CharField(max_length=7, default='#1E40AF', verbose_name='Color Secundario')
    custom_css = models.TextField(blank=True, verbose_name='CSS Personalizado')
    
    # Suscripción y estado
    subscription_plan = models.CharField(
        max_length=20, 
        choices=SUBSCRIPTION_PLANS, 
        default='basic',
        verbose_name='Plan de Suscripción'
    )
    status = models.CharField(
        max_length=20, 
        choices=STATUS_CHOICES, 
        default='trial',
        verbose_name='Estado'
    )
    trial_ends_at = models.DateTimeField(null=True, blank=True, verbose_name='Fin de Prueba')
    
    # Administrador del centro
    admin = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='managed_tenants',
        verbose_name='Administrador del Centro'
    )
    
    # Metadatos
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de Creación')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Fecha de Actualización')
    is_active = models.BooleanField(default=True, verbose_name='Activo')
    
    class Meta:
        verbose_name = 'Centro de Transformación'
        verbose_name_plural = 'Centros de Transformación'
        ordering = ['name']
    
    def __str__(self):
        return self.name
    
    @property
    def subdomain(self):
        """Subdominio del centro"""
        return f"{self.slug}.transformation-centers.com"
    
    @property
    def is_trial(self):
        """Verifica si está en período de prueba"""
        return self.status == 'trial'
    
    @property
    def can_add_courses(self):
        """Verifica si puede agregar cursos según su plan"""
        if self.subscription_plan == 'basic':
            return self.courses.count() < 5
        elif self.subscription_plan == 'premium':
            return self.courses.count() < 50
        return True  # Enterprise sin límites


class Membresia(models.Model):
    """Rol de un usuario dentro de un centro.

    El Superadmin de la plataforma no tiene membresía: se identifica con
    ``User.is_superuser``. Un usuario puede tener varias membresías, en varios
    centros o con varios roles en el mismo centro.
    """

    class Rol(models.TextChoices):
        ADMIN_CENTRO = 'ADMIN_CENTRO', 'Administrador del centro'
        REGISTRO = 'REGISTRO', 'Registro (oficina)'
        STAFF = 'STAFF', 'Staff'
        SENIOR = 'SENIOR', 'Senior'
        DIRECTOR = 'DIRECTOR', 'Director'
        ESTUDIANTE = 'ESTUDIANTE', 'Estudiante'

    # Acompañan a un grupo de estudiantes: el staff en el Básico y el Avanzado, el senior en el PL.
    ACOMPANANTES = (Rol.STAFF, Rol.SENIOR)
    # Hacen las tareas de oficina en todo el centro. El director, además, gestiona las ediciones que dirige.
    OFICINA = (Rol.REGISTRO, Rol.DIRECTOR)
    # Los que el administrador del centro da y quita desde «Equipo del centro».
    ROLES_DEL_EQUIPO = (Rol.REGISTRO, Rol.DIRECTOR, Rol.STAFF, Rol.SENIOR)

    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name='membresias',
        verbose_name='Centro',
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='membresias',
        verbose_name='Usuario',
    )
    role = models.CharField(max_length=20, choices=Rol.choices, verbose_name='Rol')
    is_active = models.BooleanField(default=True, verbose_name='Activo')
    joined_at = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de Ingreso')

    class Meta:
        verbose_name = 'Membresía'
        verbose_name_plural = 'Membresías'
        ordering = ['tenant__name', 'user__email', 'role']
        constraints = [
            models.UniqueConstraint(
                fields=['tenant', 'user', 'role'],
                name='membresia_unica_por_centro_usuario_rol',
            ),
        ]

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.email} - {self.tenant.name} ({self.get_role_display()})"
