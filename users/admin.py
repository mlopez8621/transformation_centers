from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import TokenSesion, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Admin interface for User model."""
    
    list_display = ('email', 'get_full_name', 'is_superuser', 'is_active', 'created_at')
    list_filter = ('is_superuser', 'is_active', 'is_staff', 'created_at')
    search_fields = ('email', 'first_name', 'last_name')
    ordering = ('-created_at',)
    
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Información Personal', {'fields': ('first_name', 'last_name', 'phone', 'birth_date', 'address')}),
        ('Permisos', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Fechas Importantes', {'fields': ('last_login', 'date_joined')}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'username', 'first_name', 'last_name', 'password1', 'password2'),
        }),
    )


@admin.register(TokenSesion)
class TokenSesionAdmin(admin.ModelAdmin):
    """Permite ver y revocar sesiones abiertas de la API."""

    list_display = ('user', 'created', 'last_used')
    search_fields = ('user__email',)
    readonly_fields = ('user', 'created', 'last_used')

    def has_add_permission(self, request):
        return False
