from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from centers.models import Enrollment, Program
from tenants.models import Membresia, Tenant
from tenants.tests import crear_centro, crear_edicion, crear_usuario

User = get_user_model()
Rol = Membresia.Rol


class AislamientoBase(TestCase):
    """Dos centros con sus datos y un usuario por cada rol del centro A."""

    def setUp(self):
        self.client = APIClient()
        self.admin_a = crear_usuario('admin-a@example.com')
        self.admin_b = crear_usuario('admin-b@example.com')
        self.centro_a = crear_centro('centro-a', self.admin_a)
        self.centro_b = crear_centro('centro-b', self.admin_b)
        self.edicion_a = crear_edicion(self.centro_a)
        self.edicion_b = crear_edicion(self.centro_b)
        self.programa_a = self.edicion_a.program
        self.programa_b = self.edicion_b.program
        self.inscripcion_b = Enrollment.objects.create(
            tenant=self.centro_b, course=self.edicion_b, student=crear_usuario('alumno-b@example.com'),
        )

        self.registro_a = crear_usuario('registro-a@example.com')
        self.staff_a = crear_usuario('staff-a@example.com')
        self.estudiante_a = crear_usuario('estudiante-a@example.com')
        for user, rol in [
            (self.admin_a, Rol.ADMIN_CENTRO),
            (self.registro_a, Rol.REGISTRO),
            (self.staff_a, Rol.STAFF),
            (self.estudiante_a, Rol.ESTUDIANTE),
        ]:
            Membresia.objects.create(tenant=self.centro_a, user=user, role=rol)
        Membresia.objects.create(tenant=self.centro_b, user=self.admin_b, role=Rol.ADMIN_CENTRO)

        self.superadmin = User.objects.create_superuser(
            username='root@example.com', email='root@example.com', password='clave-segura-123',
            first_name='Root', last_name='Admin',
        )

    def como(self, user):
        self.client.force_authenticate(user)
        return self

    def get(self, url, centro='centro-a'):
        return self.client.get(url, **self._encabezado(centro))

    def post(self, url, datos, centro='centro-a'):
        return self.client.post(url, datos, format='json', **self._encabezado(centro))

    def patch(self, url, datos, centro='centro-a'):
        return self.client.patch(url, datos, format='json', **self._encabezado(centro))

    def delete(self, url, centro='centro-a'):
        return self.client.delete(url, **self._encabezado(centro))

    @staticmethod
    def _encabezado(centro):
        return {'HTTP_X_CENTRO': centro} if centro else {}

    def datos_programa(self, **extra):
        return {
            'name': 'Avanzado', 'nivel': Program.Nivel.AVANZADO,
            'description': 'Taller avanzado', 'program_type': 'workshop',
            'duration_hours': 30, 'difficulty_level': 2, **extra,
        }

    @staticmethod
    def ids(respuesta):
        return {item['id'] for item in respuesta.data['results']}


class ResolucionDelCentroTests(AislamientoBase):
    def test_sin_sesion_no_hay_acceso(self):
        self.assertEqual(self.get('/api/programs/').status_code, 401)

    def test_exige_el_encabezado_x_centro(self):
        respuesta = self.como(self.admin_a).get('/api/programs/', centro=None)
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('X-Centro', str(respuesta.data))

    def test_centro_inexistente(self):
        self.assertEqual(self.como(self.admin_a).get('/api/programs/', centro='no-existe').status_code, 404)

    def test_centro_ajeno_responde_como_inexistente(self):
        self.assertEqual(self.como(self.admin_a).get('/api/programs/', centro='centro-b').status_code, 404)

    def test_centro_inactivo(self):
        Tenant.objects.filter(pk=self.centro_a.pk).update(is_active=False)
        self.assertEqual(self.como(self.admin_a).get('/api/programs/').status_code, 404)

    def test_membresia_inactiva(self):
        Membresia.objects.filter(user=self.admin_a).update(is_active=False)
        self.assertEqual(self.como(self.admin_a).get('/api/programs/').status_code, 404)

    def test_permite_el_encabezado_en_cors(self):
        respuesta = self.client.options(
            '/api/programs/',
            HTTP_ORIGIN='http://localhost:3001',
            HTTP_ACCESS_CONTROL_REQUEST_METHOD='GET',
            HTTP_ACCESS_CONTROL_REQUEST_HEADERS='authorization,x-centro',
        )
        self.assertIn('x-centro', respuesta['Access-Control-Allow-Headers'])


class DatosDeOtroCentroTests(AislamientoBase):
    def setUp(self):
        super().setUp()
        self.como(self.admin_a)

    def test_solo_lista_los_datos_del_centro(self):
        self.assertEqual(self.ids(self.get('/api/programs/')), {self.programa_a.id})
        self.assertEqual(self.ids(self.get('/api/courses/')), {self.edicion_a.id})
        self.assertEqual(self.ids(self.get('/api/enrollments/')), set())

    def test_no_ve_un_programa_de_otro_centro_por_id(self):
        self.assertEqual(self.get(f'/api/programs/{self.programa_b.id}/').status_code, 404)

    def test_no_edita_ni_borra_datos_de_otro_centro(self):
        self.assertEqual(self.patch(f'/api/programs/{self.programa_b.id}/', {'name': 'X'}).status_code, 404)
        self.assertEqual(self.delete(f'/api/courses/{self.edicion_b.id}/').status_code, 404)
        self.assertEqual(self.delete(f'/api/enrollments/{self.inscripcion_b.id}/').status_code, 404)
        self.programa_b.refresh_from_db()
        self.assertNotEqual(self.programa_b.name, 'X')
        self.assertTrue(Enrollment.objects.filter(pk=self.inscripcion_b.pk).exists())

    def test_crea_en_su_centro_aunque_el_cuerpo_diga_otro(self):
        respuesta = self.post('/api/programs/', self.datos_programa(tenant=str(self.centro_b.id)))
        self.assertEqual(respuesta.status_code, 201, respuesta.content)
        self.assertEqual(Program.objects.get(pk=respuesta.data['id']).tenant, self.centro_a)

    def test_no_mueve_un_programa_a_otro_centro(self):
        self.patch(f'/api/programs/{self.programa_a.id}/', {'tenant': str(self.centro_b.id)})
        self.programa_a.refresh_from_db()
        self.assertEqual(self.programa_a.tenant, self.centro_a)

    def test_no_crea_ediciones_con_un_programa_de_otro_centro(self):
        respuesta = self.post('/api/courses/', {
            'name': 'Avanzado 1', 'program': self.programa_b.id,
            'start_date': '2026-12-05T08:00:00Z', 'end_date': '2026-12-07T18:00:00Z', 'max_students': 20,
        })
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('program', respuesta.data)

    def test_no_inscribe_en_una_edicion_de_otro_centro_ni_crea_al_usuario(self):
        respuesta = self.post('/api/enrollments/', {
            'course': self.edicion_b.id, 'new_student_name': 'Ana', 'new_student_email': 'ana@example.com',
        })
        self.assertEqual(respuesta.status_code, 400)
        self.assertFalse(User.objects.filter(email='ana@example.com').exists())


class InscripcionesTests(AislamientoBase):
    def setUp(self):
        super().setUp()
        self.como(self.registro_a)

    def inscribir(self, email):
        return self.post('/api/enrollments/', {
            'course': self.edicion_a.id, 'new_student_name': 'Ana Pérez', 'new_student_email': email,
        })

    def test_reutiliza_a_la_persona_si_el_correo_ya_existe(self):
        respuesta = self.inscribir('ALUMNO-B@example.com')
        self.assertEqual(respuesta.status_code, 201, respuesta.content)
        self.assertEqual(User.objects.filter(email__iexact='alumno-b@example.com').count(), 1)

    def test_no_inscribe_dos_veces_en_la_misma_edicion(self):
        self.assertEqual(self.inscribir('ana@example.com').status_code, 201)
        respuesta = self.inscribir('ana@example.com')
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('course', respuesta.data)


class PermisosPorRolTests(AislamientoBase):
    def test_staff_consulta_pero_no_modifica(self):
        self.como(self.staff_a)
        self.assertEqual(self.get('/api/programs/').status_code, 200)
        self.assertEqual(self.get('/api/enrollments/').status_code, 200)
        self.assertEqual(self.post('/api/programs/', self.datos_programa()).status_code, 403)
        self.assertEqual(self.post('/api/enrollments/', {'course': self.edicion_a.id}).status_code, 403)

    def test_registro_inscribe_pero_no_gestiona_programas(self):
        self.como(self.registro_a)
        respuesta = self.post('/api/enrollments/', {
            'course': self.edicion_a.id, 'new_student_email': 'nueva@example.com',
        })
        self.assertEqual(respuesta.status_code, 201, respuesta.content)
        self.assertEqual(self.post('/api/programs/', self.datos_programa()).status_code, 403)
        self.assertEqual(self.delete(f'/api/courses/{self.edicion_a.id}/').status_code, 403)

    def test_estudiante_no_ve_la_gestion_del_centro(self):
        self.como(self.estudiante_a)
        self.assertEqual(self.get('/api/programs/').status_code, 403)
        self.assertEqual(self.get('/api/enrollments/').status_code, 403)

    def test_admin_del_centro_gestiona_programas(self):
        self.como(self.admin_a)
        self.assertEqual(self.post('/api/programs/', self.datos_programa()).status_code, 201)


class SuperadminTests(AislamientoBase):
    def setUp(self):
        super().setUp()
        self.como(self.superadmin)

    def test_sin_encabezado_consulta_todos_los_centros(self):
        respuesta = self.get('/api/programs/', centro=None)
        self.assertEqual(self.ids(respuesta), {self.programa_a.id, self.programa_b.id})

    def test_para_crear_debe_indicar_el_centro(self):
        self.assertEqual(self.post('/api/programs/', self.datos_programa(), centro=None).status_code, 400)

    def test_entra_a_cualquier_centro_sin_membresia(self):
        respuesta = self.post('/api/programs/', self.datos_programa(), centro='centro-b')
        self.assertEqual(respuesta.status_code, 201)
        self.assertEqual(Program.objects.get(pk=respuesta.data['id']).tenant, self.centro_b)


class CentrosTests(AislamientoBase):
    def ids_centros(self):
        return {item['id'] for item in self.client.get('/api/tenants/').data['results']}

    def test_cada_usuario_ve_solo_sus_centros(self):
        self.como(self.admin_a)
        self.assertEqual(self.ids_centros(), {str(self.centro_a.id)})
        self.como(self.staff_a)
        self.assertEqual(self.ids_centros(), {str(self.centro_a.id)})

    def test_el_superadmin_ve_todos(self):
        self.como(self.superadmin)
        self.assertEqual(self.ids_centros(), {str(self.centro_a.id), str(self.centro_b.id)})

    def test_solo_el_admin_del_centro_lo_edita(self):
        self.como(self.admin_a)
        self.assertEqual(self.client.patch(f'/api/tenants/{self.centro_a.id}/', {'city': 'Medellín'}).status_code, 200)
        self.assertEqual(self.client.patch(f'/api/tenants/{self.centro_b.id}/', {'city': 'Cali'}).status_code, 404)
        self.como(self.staff_a)
        self.assertEqual(self.client.patch(f'/api/tenants/{self.centro_a.id}/', {'city': 'Cali'}).status_code, 403)

    def test_crear_o_borrar_centros_es_del_superadmin(self):
        self.como(self.admin_a)
        self.assertEqual(self.client.post('/api/tenants/', {}).status_code, 403)
        self.assertEqual(self.client.delete(f'/api/tenants/{self.centro_a.id}/').status_code, 403)
        self.assertTrue(Tenant.objects.filter(pk=self.centro_a.pk).exists())
