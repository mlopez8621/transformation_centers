"""Deja una base vacía lista para usar: el superadmin y, si se pide, el primer centro con su administrador.

Se corre en cada arranque del servidor y no cambia nada de lo que ya exista, ni siquiera las claves.
"""
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from decouple import config

from tenants.models import Membresia, Tenant

User = get_user_model()


def _usuario(email, clave, nombre, **extra):
    """Crea el usuario si no existe. Devuelve (usuario, creado)."""
    existente = User.objects.filter(email__iexact=email).first()
    if existente:
        return existente, False
    nombres = nombre.split()
    user = User(
        username=email, email=email,
        first_name=nombres[0] if nombres else '', last_name=' '.join(nombres[1:]),
        **extra,
    )
    try:
        validate_password(clave, user=user)
    except ValidationError as error:
        raise CommandError(f'La clave de {email} no es válida: {" ".join(error.messages)}')
    user.set_password(clave)
    user.save()
    return user, True


class Command(BaseCommand):
    help = 'Crea el superadmin y el primer centro a partir de variables de entorno, si todavía no existen.'

    def handle(self, *args, **options):
        with transaction.atomic():
            self.superadmin()
            self.centro()

    def superadmin(self):
        email = config('SUPERADMIN_EMAIL', default='')
        clave = config('SUPERADMIN_PASSWORD', default='')
        if not email:
            self.stdout.write('SUPERADMIN_EMAIL no está definida: no se crea superadmin.')
            return
        if not User.objects.filter(email__iexact=email).exists() and not clave:
            raise CommandError('Define SUPERADMIN_PASSWORD para crear el superadmin.')
        user, creado = _usuario(email, clave, config('SUPERADMIN_NOMBRE', default='Administrador'), is_staff=True, is_superuser=True)
        self.stdout.write(f'Superadmin {user.email}: {"creado" if creado else "ya existía"}.')

    def centro(self):
        slug = config('CENTRO_SLUG', default='')
        if not slug:
            return
        if Tenant.objects.filter(slug=slug).exists():
            self.stdout.write(f'Centro {slug}: ya existía.')
            return

        admin_email = config('CENTRO_ADMIN_EMAIL', default='')
        admin_clave = config('CENTRO_ADMIN_PASSWORD', default='')
        if not admin_email:
            raise CommandError('Define CENTRO_ADMIN_EMAIL para crear el centro.')
        if not User.objects.filter(email__iexact=admin_email).exists() and not admin_clave:
            raise CommandError('Define CENTRO_ADMIN_PASSWORD para crear el administrador del centro.')
        admin, _ = _usuario(admin_email, admin_clave, config('CENTRO_ADMIN_NOMBRE', default=''))

        centro = Tenant.objects.create(
            name=config('CENTRO_NOMBRE', default=slug),
            slug=slug,
            description=config('CENTRO_DESCRIPCION', default=''),
            email=config('CENTRO_EMAIL', default=admin_email),
            phone=config('CENTRO_TELEFONO', default=''),
            address=config('CENTRO_DIRECCION', default=''),
            city=config('CENTRO_CIUDAD', default='Bogotá'),
            admin=admin,
            is_active=True,
        )
        Membresia.objects.get_or_create(tenant=centro, user=admin, defaults={'role': Membresia.Rol.ADMIN_CENTRO})
        self.stdout.write(f'Centro {slug}: creado, con {admin.email} como administrador.')
