from datetime import timedelta
from importlib import import_module

from django.apps import apps
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from centers.models import Course, Enrollment, Persona, Program
from tenants.models import Membresia
from tenants.tests import crear_centro, crear_edicion, crear_usuario

Rol = Membresia.Rol
User = get_user_model()


class PersonasBase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = crear_usuario('admin@example.com')
        self.centro = crear_centro('centro-a', self.admin)
        self.otro_centro = crear_centro('centro-b', crear_usuario('otro@example.com'))
        Membresia.objects.create(tenant=self.centro, user=self.admin, role=Rol.ADMIN_CENTRO)
        self.basico = crear_edicion(self.centro)
        self.client.force_authenticate(self.admin)

    def como(self, email, rol):
        user = crear_usuario(email)
        Membresia.objects.create(tenant=self.centro, user=user, role=rol)
        self.client.force_authenticate(user)

    def get(self, url):
        return self.client.get(url, HTTP_X_CENTRO='centro-a')

    def post(self, url, datos):
        return self.client.post(url, datos, format='json', HTTP_X_CENTRO='centro-a')

    def patch(self, url, datos):
        return self.client.patch(url, datos, format='json', HTTP_X_CENTRO='centro-a')

    def inscribir(self, edicion, email='julian@example.com', **extra):
        datos = {'course': edicion.id, 'new_student_name': 'Julián Avendaño', 'new_student_email': email, **extra}
        return self.post('/api/enrollments/', datos)

    def crear_avanzado(self):
        programa = Program.objects.create(
            tenant=self.centro, name='Avanzado', nivel=Program.Nivel.AVANZADO, description='Taller avanzado',
            program_type='workshop', duration_hours=24, difficulty_level=2,
        )
        inicio = self.basico.start_date + timedelta(days=30)
        return Course.objects.create(
            tenant=self.centro, program=programa, name='Avanzado 5',
            start_date=inicio, end_date=inicio + timedelta(days=3), max_students=20,
        )


class InscripcionCreaFichaTests(PersonasBase):
    def test_inscribir_crea_la_ficha_con_celular_y_angel(self):
        respuesta = self.inscribir(
            self.basico, new_student_celular='3001234567', angel_nombre='Marta Ruiz', angel_celular='3109876543',
        )
        self.assertEqual(respuesta.status_code, 201, respuesta.content)
        persona = Persona.objects.get(tenant=self.centro, user__email='julian@example.com')
        self.assertEqual(persona.celular, '3001234567')
        self.assertEqual((persona.angel_nombre, persona.angel_celular), ('Marta Ruiz', '3109876543'))
        self.assertEqual(respuesta.data['persona']['id'], persona.id)
        self.assertEqual(respuesta.data['persona']['angel_nombre'], 'Marta Ruiz')

    def test_la_misma_persona_sigue_de_basico_a_avanzado(self):
        self.inscribir(self.basico, new_student_celular='3001234567', angel_nombre='Marta', angel_celular='310')
        avanzado = self.crear_avanzado()
        respuesta = self.inscribir(avanzado, email='JULIAN@example.com')
        self.assertEqual(respuesta.status_code, 201, respuesta.content)

        self.assertEqual(Persona.objects.filter(tenant=self.centro).count(), 1)
        persona = Persona.objects.get(tenant=self.centro)
        self.assertEqual(persona.celular, '3001234567')
        self.assertEqual(persona.angel_nombre, 'Marta')
        ficha = self.get(f'/api/personas/{persona.id}/').data
        self.assertEqual({i['course_name'] for i in ficha['inscripciones']}, {'Básico 5', 'Avanzado 5'})

    def test_el_angel_va_completo(self):
        respuesta = self.inscribir(self.basico, angel_nombre='Marta')
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('angel_celular', respuesta.data)
        self.assertFalse(Enrollment.objects.exists())

    def test_la_ficha_es_por_centro(self):
        self.inscribir(self.basico, angel_nombre='Marta', angel_celular='310')
        julian = User.objects.get(email='julian@example.com')
        Persona.objects.create(tenant=self.otro_centro, user=julian, angel_nombre='Otro ángel', angel_celular='1')

        respuesta = self.get('/api/enrollments/')
        self.assertEqual(respuesta.data['results'][0]['persona']['angel_nombre'], 'Marta')


class PersonasApiTests(PersonasBase):
    def setUp(self):
        super().setUp()
        self.inscribir(self.basico, new_student_celular='3001234567', angel_nombre='Marta Ruiz', angel_celular='310')
        self.persona = Persona.objects.get(tenant=self.centro)
        ajeno = crear_usuario('ajeno@example.com')
        self.persona_ajena = Persona.objects.create(tenant=self.otro_centro, user=ajeno, celular='1')

    def test_lista_solo_las_del_centro(self):
        resultados = self.get('/api/personas/').data['results']
        self.assertEqual([p['email'] for p in resultados], ['julian@example.com'])
        self.assertEqual(self.get(f'/api/personas/{self.persona_ajena.id}/').status_code, 404)

    def test_busca_por_nombre_celular_o_angel(self):
        for texto in ('julián', '300123', 'marta'):
            with self.subTest(texto=texto):
                self.assertEqual(len(self.get(f'/api/personas/?q={texto}').data['results']), 1)
        self.assertEqual(len(self.get('/api/personas/?q=nadie').data['results']), 0)

    def test_crea_una_persona_sin_inscripcion(self):
        respuesta = self.post('/api/personas/', {
            'nombre': 'Laura Gómez', 'email': 'laura@example.com', 'celular': '3207654321',
        })
        self.assertEqual(respuesta.status_code, 201, respuesta.content)
        self.assertEqual(respuesta.data['nombre'], 'Laura Gómez')
        self.assertEqual(respuesta.data['inscripciones'], [])
        self.assertFalse(User.objects.get(email='laura@example.com').has_usable_password())

    def test_no_repite_la_persona_en_el_centro(self):
        respuesta = self.post('/api/personas/', {
            'nombre': 'Julián', 'email': 'JULIAN@example.com', 'celular': '1',
        })
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('email', respuesta.data)

    def test_exige_celular(self):
        respuesta = self.post('/api/personas/', {'nombre': 'Sin Celular', 'email': 'sin@example.com'})
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('celular', respuesta.data)

    def test_edita_la_ficha_y_el_angel(self):
        respuesta = self.patch(f'/api/personas/{self.persona.id}/', {
            'nombre': 'Julián Andrés Avendaño', 'celular': '3150000000',
            'angel_nombre': 'Pedro Díaz', 'angel_celular': '3161111111',
        })
        self.assertEqual(respuesta.status_code, 200, respuesta.content)
        self.persona.refresh_from_db()
        self.assertEqual(self.persona.celular, '3150000000')
        self.assertEqual(self.persona.angel_nombre, 'Pedro Díaz')
        self.assertEqual(respuesta.data['nombre'], 'Julián Andrés Avendaño')

    def test_no_deja_el_angel_a_medias(self):
        respuesta = self.patch(f'/api/personas/{self.persona.id}/', {'angel_celular': ''})
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('angel_celular', respuesta.data)

    def test_no_cambia_el_correo(self):
        respuesta = self.patch(f'/api/personas/{self.persona.id}/', {'email': 'otro-correo@example.com'})
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('email', respuesta.data)

    def test_la_persona_no_se_elimina(self):
        respuesta = self.client.delete(f'/api/personas/{self.persona.id}/', HTTP_X_CENTRO='centro-a')
        self.assertEqual(respuesta.status_code, 405)

    def test_registro_edita_y_staff_solo_consulta(self):
        self.como('registro@example.com', Rol.REGISTRO)
        self.assertEqual(self.patch(f'/api/personas/{self.persona.id}/', {'documento': '123'}).status_code, 200)

        self.como('staff@example.com', Rol.STAFF)
        self.assertEqual(self.get('/api/personas/').status_code, 200)
        self.assertEqual(self.patch(f'/api/personas/{self.persona.id}/', {'documento': '456'}).status_code, 403)

    def test_estudiante_no_ve_fichas(self):
        self.client.force_authenticate(self.persona.user)
        self.assertEqual(self.get('/api/personas/').status_code, 403)


class MigracionFichasTests(TestCase):
    def test_crea_la_ficha_de_los_inscritos_y_estudiantes(self):
        admin = crear_usuario('admin@example.com')
        centro = crear_centro('centro-a', admin)
        edicion = crear_edicion(centro)
        inscrito = crear_usuario('inscrito@example.com', phone='3001112233')
        Enrollment.objects.create(tenant=centro, student=inscrito, course=edicion)
        estudiante = crear_usuario('estudiante@example.com')
        Membresia.objects.create(tenant=centro, user=estudiante, role=Rol.ESTUDIANTE)

        migracion = import_module('centers.migrations.0005_personas')
        migracion.crear_fichas(apps, None)

        self.assertEqual(
            set(Persona.objects.values_list('user__email', flat=True)),
            {'inscrito@example.com', 'estudiante@example.com'},
        )
        self.assertEqual(Persona.objects.get(user=inscrito).celular, '3001112233')
