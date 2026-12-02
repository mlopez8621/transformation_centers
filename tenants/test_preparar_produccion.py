import os
from io import StringIO
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.test import TestCase

from tenants.models import Membresia, Tenant

User = get_user_model()

SUPERADMIN = {'SUPERADMIN_EMAIL': 'super@example.com', 'SUPERADMIN_PASSWORD': 'Clave-Super-2026'}
CENTRO = {
    'CENTRO_SLUG': 'lidera-tu-ser', 'CENTRO_NOMBRE': 'lidera tu ser',
    'CENTRO_ADMIN_EMAIL': 'dueno@example.com', 'CENTRO_ADMIN_PASSWORD': 'Clave-Dueno-2026',
    'CENTRO_ADMIN_NOMBRE': 'Ana María Ruiz',
}


def preparar(**variables):
    with mock.patch.dict(os.environ, variables):
        call_command('preparar_produccion', stdout=StringIO())


class PrepararProduccionTests(TestCase):
    def test_crea_superadmin_y_centro_con_su_administrador(self):
        preparar(**SUPERADMIN, **CENTRO)
        superadmin = User.objects.get(email='super@example.com')
        self.assertTrue(superadmin.is_superuser and superadmin.is_staff)
        self.assertTrue(superadmin.check_password('Clave-Super-2026'))

        centro = Tenant.objects.get(slug='lidera-tu-ser')
        dueno = User.objects.get(email='dueno@example.com')
        self.assertEqual((centro.name, centro.admin, centro.email), ('lidera tu ser', dueno, 'dueno@example.com'))
        self.assertEqual((dueno.first_name, dueno.last_name), ('Ana', 'María Ruiz'))
        self.assertFalse(dueno.is_superuser)
        self.assertTrue(Membresia.objects.filter(tenant=centro, user=dueno, role=Membresia.Rol.ADMIN_CENTRO).exists())

    def test_no_cambia_lo_que_ya_existe(self):
        preparar(**SUPERADMIN, **CENTRO)
        preparar(**{**SUPERADMIN, 'SUPERADMIN_PASSWORD': 'Otra-Clave-2026'}, **{**CENTRO, 'CENTRO_NOMBRE': 'Otro nombre'})
        self.assertTrue(User.objects.get(email='super@example.com').check_password('Clave-Super-2026'))
        self.assertEqual(Tenant.objects.get().name, 'lidera tu ser')
        self.assertEqual(User.objects.count(), 2)

    def test_sin_variables_no_hace_nada(self):
        preparar()
        self.assertFalse(User.objects.exists())

    def test_sin_centro_solo_crea_el_superadmin(self):
        preparar(**SUPERADMIN)
        self.assertEqual(User.objects.count(), 1)
        self.assertFalse(Tenant.objects.exists())

    def test_clave_debil_no_crea_nada(self):
        with self.assertRaisesMessage(CommandError, 'no es válida'):
            preparar(**SUPERADMIN, **{**CENTRO, 'CENTRO_ADMIN_PASSWORD': '123'})
        self.assertFalse(User.objects.exists())
        self.assertFalse(Tenant.objects.exists())

    def test_exige_la_clave_de_un_usuario_nuevo(self):
        with self.assertRaises(CommandError):
            preparar(SUPERADMIN_EMAIL='super@example.com')

    def test_exige_el_administrador_del_centro(self):
        with self.assertRaisesMessage(CommandError, 'CENTRO_ADMIN_EMAIL'):
            preparar(CENTRO_SLUG='otro')
