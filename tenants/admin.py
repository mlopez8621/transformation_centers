from django.contrib import admin
from .models import Tenant, TenantUser


@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'subscription_plan', 'status', 'admin', 'created_at')
    list_filter = ('subscription_plan', 'status', 'is_active', 'created_at')
    search_fields = ('name', 'slug', 'email', 'admin__email')
    ordering = ('-created_at',)
    raw_id_fields = ('admin',)
    
    fieldsets = (
        ('Información Básica', {
            'fields': ('name', 'slug', 'description', 'logo')
        }),
        ('Contacto', {
            'fields': ('email', 'phone', 'website', 'address', 'city', 'country')
        }),
        ('Branding', {
            'fields': ('primary_color', 'secondary_color', 'custom_css')
        }),
        ('Suscripción', {
            'fields': ('subscription_plan', 'status', 'trial_ends_at')
        }),
        ('Administración', {
            'fields': ('admin', 'is_active', 'created_at', 'updated_at')
        }),
    )
    readonly_fields = ('created_at', 'updated_at')


@admin.register(TenantUser)
class TenantUserAdmin(admin.ModelAdmin):
    list_display = ('user', 'tenant', 'role', 'is_active', 'joined_at')
    list_filter = ('role', 'is_active', 'tenant', 'joined_at')
    search_fields = ('user__first_name', 'user__last_name', 'user__email', 'tenant__name')
    ordering = ('-joined_at',)
    raw_id_fields = ('user', 'tenant')
