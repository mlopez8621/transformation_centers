from datetime import datetime, timezone as dt_timezone
from importlib import import_module

from django.apps import apps
from django.conf import settings
from django.test import TestCase
from rest_framework.test import APIClient

from centers.models import Course, Program, TransformationCenter
from tenants.models import Membresia, Tenant
from tenants.tests import crear_centro, crear_usuario

migracion_niveles = import_module('centers.migrations.0003_program_nivel_course_center_opcional')
migracion_pais = import_module('tenants.migrations.0005_tenant_pais_colombia')


class NivelPorNombreTests(TestCase):
    def test_deduce_el_nivel_de_los_programas_existentes(self):
        casos = {
            'Basico': 'BASICO',
            'Básico intensivo': 'BASICO',
            'Avanzado': 'AVANZADO',
            'AVANZADO 2': 'AVANZADO',
            'Programa de Liderazgo': 'PL',
            'PL 5': 'PL',
            'Plenitud': 'BASICO',
        }
        for nombre, nivel in casos.items():
            with self.subTest(nombre=nombre):
                self.assertEqual(migracion_niveles.nivel_por_nombre(nombre), nivel)

    def test_la_migracion_asigna_el_nivel_a_cada_programa(self):
        centro = crear_centro('centro-a', crear_usuario('dueno@example.com'))
        datos = {'tenant': centro, 'description': 'x', 'program_type': 'workshop',
                 'duration_hours': 24, 'difficulty_level': 1}
        basico = Program.objects.create(name='Basico', nivel='', **datos)
        avanzado = Program.objects.create(name='Avanzado', nivel='', **datos)

        migracion_niveles.asignar_niveles(apps, None)

        basico.refresh_from_db()
        avanzado.refresh_from_db()
        self.assertEqual(basico.nivel, Program.Nivel.BASICO)
        self.assertEqual(avanzado.nivel, Program.Nivel.AVANZADO)


class ProgramasYEdicionesTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.dueno = crear_usuario('dueno@example.com')
        self.centro = crear_centro('centro-a', self.dueno)
        Membresia.objects.create(tenant=self.centro, user=self.dueno, role=Membresia.Rol.ADMIN_CENTRO)
        self.client.force_authenticate(self.dueno)

    def crear_programa(self, **extra):
        datos = {'name': 'Programa de Liderazgo', 'nivel': 'PL', 'description': 'PL',
                 'program_type': 'workshop', 'duration_hours': 72, 'difficulty_level': 3, **extra}
        return self.client.post('/api/programs/', datos, format='json', HTTP_X_CENTRO='centro-a')

    def crear_edicion(self, programa_id, inicio='2026-12-05T08:00', fin='2026-12-07T18:00'):
        return self.client.post('/api/courses/', {
            'name': 'PL 5', 'program': programa_id, 'start_date': inicio, 'end_date': fin, 'max_students': 30,
        }, format='json', HTTP_X_CENTRO='centro-a')

    def test_el_programa_exige_nivel(self):
        respuesta = self.crear_programa(nivel=None)
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('nivel', respuesta.data)

    def test_rechaza_niveles_que_no_existen(self):
        self.assertEqual(self.crear_programa(nivel='EXPERTO').status_code, 400)

    def test_la_edicion_muestra_el_nivel_de_su_programa(self):
        programa = self.crear_programa().data
        respuesta = self.crear_edicion(programa['id'])
        self.assertEqual(respuesta.status_code, 201, respuesta.content)
        self.assertEqual(respuesta.data['nivel'], 'PL')

    def test_la_edicion_ya_no_crea_sedes_heredadas(self):
        programa = self.crear_programa().data
        respuesta = self.crear_edicion(programa['id'])
        self.assertIsNone(Course.objects.get(pk=respuesta.data['id']).center)
        self.assertFalse(TransformationCenter.objects.exists())
        self.assertNotIn('center', respuesta.data)

    def test_las_horas_sin_zona_se_entienden_en_hora_de_bogota(self):
        programa = self.crear_programa().data
        respuesta = self.crear_edicion(programa['id'], inicio='2026-12-05T08:00')
        inicio = Course.objects.get(pk=respuesta.data['id']).start_date
        self.assertEqual(inicio, datetime(2026, 12, 5, 13, 0, tzinfo=dt_timezone.utc))
        self.assertTrue(respuesta.data['start_date'].endswith('-05:00'))


class ConfiguracionRegionalTests(TestCase):
    def test_zona_horaria_e_idioma_de_colombia(self):
        self.assertEqual(settings.TIME_ZONE, 'America/Bogota')
        self.assertEqual(settings.LANGUAGE_CODE, 'es-co')

    def test_los_centros_nuevos_quedan_en_colombia(self):
        centro = crear_centro('centro-a', crear_usuario('dueno@example.com'))
        self.assertEqual(centro.country, 'Colombia')

    def test_la_migracion_corrige_el_pais_por_defecto_anterior(self):
        centro = crear_centro('centro-a', crear_usuario('dueno@example.com'), country='España')
        otro = crear_centro('centro-b', crear_usuario('otro@example.com'), country='México')

        migracion_pais.corregir_pais(apps, None)

        self.assertEqual(Tenant.objects.get(pk=centro.pk).country, 'Colombia')
        self.assertEqual(Tenant.objects.get(pk=otro.pk).country, 'México')
