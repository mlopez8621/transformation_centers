from datetime import timedelta
from importlib import import_module

from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from centers.models import Course, Enrollment, Program, TransformationCenter
from tenants.models import Membresia, Tenant

User = get_user_model()


def crear_usuario(email, **extra):
    return User.objects.create_user(
        username=email,
        email=email,
        password='clave-segura-123',
        first_name='Nombre',
        last_name='Apellido',
        **extra,
    )


def crear_centro(slug, admin, **extra):
    return Tenant.objects.create(
        name=f'Centro {slug}',
        slug=slug,
        description='Centro de prueba',
        phone='3000000000',
        email=f'{slug}@example.com',
        address='Calle 1',
        city='Bogotá',
        admin=admin,
        **extra,
    )


def crear_edicion(tenant):
    programa = Program.objects.create(
        tenant=tenant,
        name='Básico',
        nivel=Program.Nivel.BASICO,
        description='Taller básico',
        program_type='workshop',
        duration_hours=24,
        difficulty_level=1,
    )
    sede = TransformationCenter.objects.create(
        name=tenant.name,
        description=tenant.description,
        address=tenant.address,
        city=tenant.city,
        postal_code='00000',
        phone=tenant.phone,
        email=tenant.email,
        capacity=100,
    )
    inicio = timezone.now()
    return Course.objects.create(
        tenant=tenant,
        program=programa,
        center=sede,
        name='Básico 5',
        start_date=inicio,
        end_date=inicio + timedelta(days=3),
        max_students=20,
    )


class MembresiaModeloTests(TestCase):
    def setUp(self):
        self.dueno = crear_usuario('dueno@example.com')
        self.centro = crear_centro('centro-a', self.dueno)

    def test_no_permite_repetir_el_mismo_rol_en_el_mismo_centro(self):
        Membresia.objects.create(tenant=self.centro, user=self.dueno, role=Membresia.Rol.STAFF)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Membresia.objects.create(tenant=self.centro, user=self.dueno, role=Membresia.Rol.STAFF)

    def test_permite_varios_roles_en_el_mismo_centro(self):
        Membresia.objects.create(tenant=self.centro, user=self.dueno, role=Membresia.Rol.ADMIN_CENTRO)
        Membresia.objects.create(tenant=self.centro, user=self.dueno, role=Membresia.Rol.REGISTRO)
        self.assertEqual(
            self.dueno.roles_en(self.centro),
            {Membresia.Rol.ADMIN_CENTRO, Membresia.Rol.REGISTRO},
        )


class RolesUsuarioTests(TestCase):
    def setUp(self):
        self.dueno = crear_usuario('dueno@example.com')
        self.centro_a = crear_centro('centro-a', self.dueno)
        self.centro_b = crear_centro('centro-b', crear_usuario('otro@example.com'))
        self.staff = crear_usuario('staff@example.com')
        Membresia.objects.create(tenant=self.centro_a, user=self.staff, role=Membresia.Rol.STAFF)

    def test_el_rol_solo_vale_en_su_centro(self):
        self.assertTrue(self.staff.tiene_rol(self.centro_a, Membresia.Rol.STAFF))
        self.assertFalse(self.staff.tiene_rol(self.centro_b, Membresia.Rol.STAFF))

    def test_membresia_inactiva_no_da_rol(self):
        Membresia.objects.filter(user=self.staff).update(is_active=False)
        self.assertEqual(self.staff.roles_en(self.centro_a), set())

    def test_sin_centro_no_hay_roles(self):
        self.assertEqual(self.staff.roles_en(None), set())

    def test_superadmin_depende_de_is_superuser(self):
        superadmin = User.objects.create_superuser(
            username='root@example.com', email='root@example.com', password='clave-segura-123',
            first_name='Root', last_name='Admin',
        )
        self.assertTrue(superadmin.es_superadmin)
        self.assertFalse(self.staff.es_superadmin)
        self.assertEqual(superadmin.roles_en(self.centro_a), set())


class AltaDeMembresiasTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_registrar_un_centro_crea_la_membresia_del_dueno(self):
        respuesta = self.client.post('/api/register/center/', {
            'name': 'Centro nuevo',
            'slug': 'centro-nuevo',
            'description': 'Descripción',
            'email': 'centro@example.com',
            'phone': '3000000000',
            'address': 'Calle 1',
            'city': 'Bogotá',
            'admin_name': 'Ana Dueña',
            'admin_email': 'ana@example.com',
            'admin_phone': '3001111111',
            'admin_password': 'Lider-Segura-2026',
        }, format='json')

        self.assertEqual(respuesta.status_code, 201, respuesta.content)
        centro = Tenant.objects.get(slug='centro-nuevo')
        dueno = User.objects.get(email='ana@example.com')
        self.assertTrue(dueno.tiene_rol(centro, Membresia.Rol.ADMIN_CENTRO))

    def test_inscribir_a_alguien_le_da_el_rol_de_estudiante_en_ese_centro(self):
        dueno = crear_usuario('dueno@example.com')
        centro = crear_centro('centro-a', dueno)
        Membresia.objects.create(tenant=centro, user=dueno, role=Membresia.Rol.ADMIN_CENTRO)
        edicion = crear_edicion(centro)
        self.client.force_authenticate(dueno)

        respuesta = self.client.post('/api/enrollments/', {
            'course': edicion.id,
            'new_student_name': 'Julián Prueba',
            'new_student_email': 'julian@example.com',
        }, format='json', HTTP_X_CENTRO='centro-a')

        self.assertEqual(respuesta.status_code, 201, respuesta.content)
        estudiante = User.objects.get(email='julian@example.com')
        self.assertTrue(estudiante.tiene_rol(centro, Membresia.Rol.ESTUDIANTE))


class MigracionMembresiasInicialesTests(TestCase):
    """Valida la migración de datos 0004 sobre datos como los de producción."""

    def setUp(self):
        self.migracion = import_module('tenants.migrations.0004_membresias_iniciales')
        self.dueno = crear_usuario('dueno@example.com')
        self.centro = crear_centro('lidera-tu-ser', self.dueno)
        self.estudiante = crear_usuario('estudiante@example.com')
        Enrollment.objects.create(
            tenant=self.centro,
            student=self.estudiante,
            course=crear_edicion(self.centro),
        )
        self.superadmin = User.objects.create_superuser(
            username='root@example.com', email='root@example.com', password='clave-segura-123',
            first_name='Root', last_name='Admin',
        )

    def ejecutar(self):
        self.migracion.crear_membresias_iniciales(apps, None)

    def test_asigna_dueno_y_estudiante(self):
        self.ejecutar()
        self.assertTrue(self.dueno.tiene_rol(self.centro, Membresia.Rol.ADMIN_CENTRO))
        self.assertTrue(self.estudiante.tiene_rol(self.centro, Membresia.Rol.ESTUDIANTE))

    def test_no_da_membresia_al_superadmin(self):
        self.ejecutar()
        self.assertFalse(Membresia.objects.filter(user=self.superadmin).exists())

    def test_se_puede_ejecutar_dos_veces_sin_duplicar(self):
        self.ejecutar()
        self.ejecutar()
        self.assertEqual(Membresia.objects.count(), 2)
