from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from tenants.models import Membresia, Tenant
from users.models import TokenSesion

User = get_user_model()
CLAVE = 'clave-segura-123'


def crear_usuario(email, **extra):
    return User.objects.create_user(
        username=email, email=email, password=CLAVE,
        first_name='Nombre', last_name='Apellido', **extra,
    )


def crear_centro(slug, admin, **extra):
    return Tenant.objects.create(
        name=f'Centro {slug}', slug=slug, description='Centro de prueba',
        phone='3000000000', email=f'{slug}@example.com', address='Calle 1',
        city='Bogotá', admin=admin, **extra,
    )


class AutenticacionBase(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.dueno = crear_usuario('Dueno@Example.com')
        self.centro = crear_centro('centro-a', self.dueno)
        Membresia.objects.create(tenant=self.centro, user=self.dueno, role=Membresia.Rol.ADMIN_CENTRO)

    def login(self, email='dueno@example.com', password=CLAVE):
        return self.client.post('/api/auth/login/', {'email': email, 'password': password}, format='json')

    def autenticar(self):
        token = self.login().data['token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token}')
        return token


class LoginTests(AutenticacionBase):
    def test_devuelve_token_y_membresias(self):
        respuesta = self.login()

        self.assertEqual(respuesta.status_code, 200, respuesta.content)
        self.assertTrue(respuesta.data['token'])
        self.assertEqual(respuesta.data['usuario']['email'], self.dueno.email)
        self.assertFalse(respuesta.data['usuario']['es_superadmin'])
        self.assertEqual(respuesta.data['membresias'], [{
            'centro_id': str(self.centro.id),
            'centro_slug': 'centro-a',
            'centro_nombre': 'Centro centro-a',
            'rol': Membresia.Rol.ADMIN_CENTRO,
        }])
        self.assertEqual(respuesta.data['inactividad_segundos'], 15 * 60)

    def test_el_correo_no_distingue_mayusculas(self):
        self.assertEqual(self.login(email='DUENO@example.COM').status_code, 200)

    def test_guarda_solo_el_hash_del_token(self):
        token = self.login().data['token']
        self.assertFalse(TokenSesion.objects.filter(digest=token).exists())
        self.assertTrue(TokenSesion.objects.filter(digest=TokenSesion.digerir(token)).exists())

    def test_rechaza_contrasena_incorrecta(self):
        respuesta = self.login(password='otra')
        self.assertEqual(respuesta.status_code, 400)
        self.assertNotIn('token', respuesta.data)

    def test_rechaza_usuario_inexistente_con_el_mismo_mensaje(self):
        incorrecta = self.login(password='otra')
        inexistente = self.login(email='nadie@example.com')
        self.assertEqual(inexistente.status_code, 400)
        self.assertEqual(inexistente.data, incorrecta.data)

    def test_rechaza_usuario_inactivo(self):
        User.objects.filter(pk=self.dueno.pk).update(is_active=False)
        self.assertEqual(self.login().status_code, 400)

    def test_rechaza_usuario_sin_centros(self):
        crear_usuario('suelto@example.com')
        respuesta = self.login(email='suelto@example.com')
        self.assertEqual(respuesta.status_code, 403)
        self.assertFalse(TokenSesion.objects.exists())

    def test_ignora_membresias_inactivas_y_centros_inactivos(self):
        otro = crear_centro('centro-b', crear_usuario('otro@example.com'), is_active=False)
        Membresia.objects.create(tenant=otro, user=self.dueno, role=Membresia.Rol.STAFF)
        Membresia.objects.filter(tenant=self.centro).update(is_active=False)
        self.assertEqual(self.login().status_code, 403)

    def test_superadmin_entra_sin_membresias(self):
        User.objects.create_superuser(
            username='root@example.com', email='root@example.com', password=CLAVE,
            first_name='Root', last_name='Admin',
        )
        respuesta = self.login(email='root@example.com')
        self.assertEqual(respuesta.status_code, 200)
        self.assertTrue(respuesta.data['usuario']['es_superadmin'])
        self.assertEqual(respuesta.data['membresias'], [])

    def test_el_login_provisional_ya_no_existe(self):
        respuesta = self.client.post('/api/auth/admin-login/', {}, format='json')
        self.assertEqual(respuesta.status_code, 404)

    def test_limita_los_intentos_de_login(self):
        for _ in range(10):
            self.login(password='otra')
        self.assertEqual(self.login().status_code, 429)


class TokenTests(AutenticacionBase):
    def test_me_requiere_token(self):
        self.assertEqual(self.client.get('/api/auth/me/').status_code, 401)

    def test_me_devuelve_la_sesion(self):
        self.autenticar()
        respuesta = self.client.get('/api/auth/me/')
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['membresias'][0]['centro_slug'], 'centro-a')

    def test_token_inventado_no_sirve(self):
        self.client.credentials(HTTP_AUTHORIZATION='Token inventado')
        self.assertEqual(self.client.get('/api/auth/me/').status_code, 401)

    def test_vence_tras_15_minutos_sin_uso(self):
        self.autenticar()
        TokenSesion.objects.update(last_used=timezone.now() - timedelta(minutes=15, seconds=1))

        respuesta = self.client.get('/api/auth/me/')

        self.assertEqual(respuesta.status_code, 401)
        self.assertIn('inactividad', str(respuesta.data['detail']))
        self.assertFalse(TokenSesion.objects.exists())

    def test_usarlo_reinicia_el_contador(self):
        self.autenticar()
        TokenSesion.objects.update(last_used=timezone.now() - timedelta(minutes=14))

        self.assertEqual(self.client.get('/api/auth/me/').status_code, 200)

        token = TokenSesion.objects.get()
        self.assertLess(timezone.now() - token.last_used, timedelta(minutes=1))

    def test_usuario_desactivado_pierde_el_acceso(self):
        self.autenticar()
        User.objects.filter(pk=self.dueno.pk).update(is_active=False)
        self.assertEqual(self.client.get('/api/auth/me/').status_code, 401)

    def test_logout_invalida_el_token(self):
        self.autenticar()
        self.assertEqual(self.client.post('/api/auth/logout/').status_code, 204)
        self.assertEqual(self.client.get('/api/auth/me/').status_code, 401)

    def test_logout_solo_cierra_la_sesion_actual(self):
        self.login()
        self.autenticar()
        self.client.post('/api/auth/logout/')
        self.assertEqual(TokenSesion.objects.count(), 1)

    def test_login_limpia_tokens_vencidos_del_usuario(self):
        self.login()
        TokenSesion.objects.update(last_used=timezone.now() - timedelta(hours=1))
        self.login()
        self.assertEqual(TokenSesion.objects.count(), 1)


class RegistroConContrasenaTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def registrar(self, password):
        return self.client.post('/api/register/center/', {
            'name': 'Centro nuevo', 'slug': 'centro-nuevo', 'description': 'Descripción',
            'email': 'centro@example.com', 'phone': '3000000000', 'address': 'Calle 1',
            'city': 'Bogotá', 'admin_name': 'Ana Dueña', 'admin_email': 'ana@example.com',
            'admin_phone': '3001111111', 'admin_password': password,
        }, format='json')

    def test_el_dueno_puede_iniciar_sesion_despues_de_registrarse(self):
        self.assertEqual(self.registrar('Lider-Segura-2026').status_code, 201)

        respuesta = self.client.post(
            '/api/auth/login/', {'email': 'ana@example.com', 'password': 'Lider-Segura-2026'}, format='json',
        )

        self.assertEqual(respuesta.status_code, 200, respuesta.content)
        self.assertEqual(respuesta.data['membresias'][0]['rol'], Membresia.Rol.ADMIN_CENTRO)

    def test_rechaza_contrasena_debil_sin_crear_nada(self):
        respuesta = self.registrar('12345678')
        self.assertEqual(respuesta.status_code, 400)
        self.assertFalse(User.objects.filter(email='ana@example.com').exists())
        self.assertFalse(Tenant.objects.filter(slug='centro-nuevo').exists())

    def test_exige_contrasena(self):
        respuesta = self.registrar('')
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('admin_password', respuesta.data['error'])
