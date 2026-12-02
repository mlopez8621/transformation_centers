"""Equipo del centro: quién es oficina, staff o senior. Lo gestiona el administrador del centro."""

from django.contrib.auth import get_user_model
from django.db import transaction

from tenants.models import Membresia

Rol = Membresia.Rol


def miembros_del_equipo(tenant):
    """Quienes administran el centro o tienen o tuvieron en él un rol del equipo."""
    return get_user_model().objects.filter(
        membresias__tenant=tenant, membresias__role__in=(Rol.ADMIN_CENTRO, *Membresia.ROLES_DEL_EQUIPO),
    ).distinct().order_by('first_name', 'last_name', 'email')


def la_gestiona_el_centro(user, tenant):
    """El centro solo cambia la clave y los datos de cuentas que son solo suyas.

    No lo son las del superadmin, las de quien administra el centro ni las que se usan en otro centro.
    """
    if user.is_superuser or user.is_staff:
        return False
    return all(m.tenant_id == tenant.id and m.role != Rol.ADMIN_CENTRO for m in user.membresias.all())


def poner_roles(user, tenant, roles):
    """Deja activos en el centro exactamente esos roles del equipo.

    Los que se quitan quedan inactivos, no se borran: el historial de la persona en sus grupos se conserva.
    """
    with transaction.atomic():
        for rol in Membresia.ROLES_DEL_EQUIPO:
            if rol in roles:
                membresia, _ = Membresia.objects.get_or_create(tenant=tenant, user=user, role=rol)
                if not membresia.is_active:
                    membresia.is_active = True
                    membresia.save(update_fields=['is_active'])
            else:
                Membresia.objects.filter(tenant=tenant, user=user, role=rol, is_active=True).update(is_active=False)
