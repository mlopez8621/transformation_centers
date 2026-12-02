from rest_framework.test import APIClient

from centers.models import Enrollment, NotaObservador
from centers.test_desercion import DesercionBase
from tenants.models import Membresia
from tenants.tests import crear_centro, crear_usuario

Rol = Membresia.Rol


class GruposBase(DesercionBase):
    def setUp(self):
        super().setUp()
        self.laura = self.miembro('laura@example.com', Rol.STAFF)
        self.pedro = self.miembro('pedro@example.com', Rol.STAFF)
        self.registro = self.miembro('registro@example.com', Rol.REGISTRO)
        self.personas = {}
        self.inscripciones = {}
        for nombre in ('ana', 'beto', 'carla', 'dario', 'elena'):
            persona, inscripcion = self.inscrito(f'{nombre}@example.com')
            inscripcion.student.first_name = nombre.capitalize()
            inscripcion.student.last_name = ''
            inscripcion.student.save()
            self.personas[nombre] = persona
            self.inscripciones[nombre] = inscripcion

    def miembro(self, email, rol):
        user = crear_usuario(email)
        Membresia.objects.create(tenant=self.centro, user=user, role=rol)
        return user

    def como(self, user):
        client = APIClient()
        client.force_authenticate(user)
        return client

    def get(self, url, user=None, centro='centro-a'):
        return self.como(user or self.admin).get(url, HTTP_X_CENTRO=centro)

    def post(self, url, data, user=None, centro='centro-a'):
        return self.como(user or self.admin).post(url, data, format='json', HTTP_X_CENTRO=centro)

    def asignar(self, staff, *nombres):
        Enrollment.objects.filter(pk__in=[self.inscripciones[n].pk for n in nombres]).update(staff=staff)
        for nombre in nombres:
            self.inscripciones[nombre].refresh_from_db()

    def grupo_de(self, respuesta, staff):
        grupo = next(g for g in respuesta.data['grupos'] if g['staff'] == staff.id)
        return sorted(e['nombre'] for e in grupo['estudiantes'])


class GruposDeEdicionTests(GruposBase):
    def url(self, accion=''):
        return f'/api/courses/{self.basico.id}/{accion}'

    def test_lista_cada_staff_con_su_grupo_y_los_sin_asignar(self):
        self.asignar(self.laura, 'ana', 'beto')
        respuesta = self.get(self.url('grupos/'))
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual([g['email'] for g in respuesta.data['grupos']], ['laura@example.com', 'pedro@example.com'])
        self.assertEqual(self.grupo_de(respuesta, self.laura), ['Ana', 'Beto'])
        self.assertEqual(self.grupo_de(respuesta, self.pedro), [])
        self.assertEqual([e['nombre'] for e in respuesta.data['sin_asignar']], ['Carla', 'Dario', 'Elena'])

    def test_no_muestra_retirados_ni_rechazados(self):
        Enrollment.objects.filter(pk=self.inscripciones['ana'].pk).update(status='dropped')
        Enrollment.objects.filter(pk=self.inscripciones['beto'].pk).update(status='rejected')
        respuesta = self.get(self.url('grupos/'))
        self.assertEqual([e['nombre'] for e in respuesta.data['sin_asignar']], ['Carla', 'Dario', 'Elena'])

    def test_staff_inactivo_deja_a_sus_estudiantes_sin_asignar(self):
        self.asignar(self.laura, 'ana')
        Membresia.objects.filter(user=self.laura).update(is_active=False)
        respuesta = self.get(self.url('grupos/'))
        self.assertEqual(len(respuesta.data['grupos']), 1)
        self.assertIn('Ana', [e['nombre'] for e in respuesta.data['sin_asignar']])

    def test_staff_y_registro_ven_los_grupos(self):
        self.assertEqual(self.get(self.url('grupos/'), self.laura).status_code, 200)
        self.assertEqual(self.get(self.url('grupos/'), self.registro).status_code, 200)

    def test_asignar_y_quitar_staff(self):
        ids = [self.inscripciones['ana'].id, self.inscripciones['carla'].id]
        respuesta = self.post(self.url('asignar-staff/'), {'inscripciones': ids, 'staff': self.pedro.id})
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(self.grupo_de(respuesta, self.pedro), ['Ana', 'Carla'])

        respuesta = self.post(self.url('asignar-staff/'), {'inscripciones': ids[:1], 'staff': None})
        self.assertEqual(self.grupo_de(respuesta, self.pedro), ['Carla'])
        self.assertIsNone(Enrollment.objects.get(pk=ids[0]).staff)

    def test_solo_el_administrador_asigna(self):
        datos = {'inscripciones': [self.inscripciones['ana'].id], 'staff': self.laura.id}
        self.assertEqual(self.post(self.url('asignar-staff/'), datos, self.registro).status_code, 403)
        self.assertEqual(self.post(self.url('asignar-staff/'), datos, self.laura).status_code, 403)

    def test_rechaza_quien_no_es_staff_del_centro(self):
        datos = {'inscripciones': [self.inscripciones['ana'].id], 'staff': self.registro.id}
        respuesta = self.post(self.url('asignar-staff/'), datos)
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('staff', respuesta.data)

    def test_rechaza_inscripciones_de_otra_edicion(self):
        otra = self.edicion('Básico 6', 20)
        _, ajena = self.inscrito('ajena@example.com', edicion=otra)
        datos = {'inscripciones': [ajena.id], 'staff': self.laura.id}
        respuesta = self.post(self.url('asignar-staff/'), datos)
        self.assertEqual(respuesta.status_code, 400)
        self.assertIsNone(Enrollment.objects.get(pk=ajena.pk).staff)

    def test_repartir_equilibra_los_grupos(self):
        self.asignar(self.laura, 'ana', 'beto')
        respuesta = self.post(self.url('repartir-staff/'), {'staff': [self.laura.id, self.pedro.id]})
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(self.grupo_de(respuesta, self.laura), ['Ana', 'Beto', 'Elena'])
        self.assertEqual(self.grupo_de(respuesta, self.pedro), ['Carla', 'Dario'])
        self.assertEqual(respuesta.data['sin_asignar'], [])

    def test_repartir_no_mueve_a_quien_ya_tiene_staff(self):
        self.asignar(self.pedro, 'ana')
        respuesta = self.post(self.url('repartir-staff/'), {'staff': [self.laura.id]})
        self.assertEqual(self.grupo_de(respuesta, self.pedro), ['Ana'])
        self.assertEqual(self.grupo_de(respuesta, self.laura), ['Beto', 'Carla', 'Dario', 'Elena'])

    def test_la_inscripcion_muestra_su_staff_pero_no_se_cambia_al_editarla(self):
        self.asignar(self.laura, 'ana')
        url = f'/api/enrollments/{self.inscripciones["ana"].id}/'
        self.assertEqual(self.get(url).data['staff'], self.laura.id)
        self.como(self.admin).patch(url, {'staff': self.pedro.id}, format='json', HTTP_X_CENTRO='centro-a')
        self.assertEqual(Enrollment.objects.get(pk=self.inscripciones['ana'].pk).staff, self.laura)


class MiGrupoTests(GruposBase):
    def test_el_staff_ve_solo_su_grupo(self):
        self.asignar(self.laura, 'ana', 'beto')
        self.asignar(self.pedro, 'carla')
        self.llego(self.inscripciones['ana'], 1, 2)
        respuesta = self.get('/api/mi-grupo/', self.laura)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual([e['nombre'] for e in respuesta.data['results']], ['Ana', 'Beto'])
        ana = respuesta.data['results'][0]
        self.assertEqual((ana['dias_cerrados'], ana['dias_faltados']), (2, 0))
        self.assertEqual((ana['celular'], ana['angel_nombre']), ('300', 'Marta'))
        self.assertEqual(respuesta.data['results'][1]['dias_faltados'], 2)

    def test_filtra_por_edicion(self):
        otra = self.edicion('Básico 6', 20)
        _, ajena = self.inscrito('frida@example.com', edicion=otra, staff=self.laura)
        self.asignar(self.laura, 'ana')
        respuesta = self.get(f'/api/mi-grupo/?course={otra.id}', self.laura)
        self.assertEqual([e['inscripcion'] for e in respuesta.data['results']], [ajena.id])

    def test_registro_no_tiene_grupo(self):
        self.assertEqual(self.get('/api/mi-grupo/', self.registro).status_code, 403)


class NotasTests(GruposBase):
    def setUp(self):
        super().setUp()
        self.asignar(self.laura, 'ana')
        self.asignar(self.pedro, 'beto')

    def anotar(self, user, nombre, texto='Llegó tarde y lo reconoció.', tipo='OBSERVACION'):
        datos = {'inscripcion': self.inscripciones[nombre].id, 'texto': texto, 'tipo': tipo}
        return self.post('/api/notas/', datos, user)

    def test_el_staff_anota_a_su_estudiante(self):
        respuesta = self.anotar(self.laura, 'ana', tipo='FALTA')
        self.assertEqual(respuesta.status_code, 201, respuesta.data)
        self.assertEqual(respuesta.data['autor'], self.laura.id)
        self.assertEqual(respuesta.data['tipo_nombre'], 'Falta')
        self.assertEqual(respuesta.data['course_name'], 'Básico 5')
        self.assertIsNotNone(respuesta.data['created_at'])

    def test_el_staff_no_anota_fuera_de_su_grupo(self):
        self.assertEqual(self.anotar(self.laura, 'beto').status_code, 403)
        self.assertFalse(NotaObservador.objects.exists())

    def test_el_administrador_anota_a_cualquiera(self):
        self.assertEqual(self.anotar(self.admin, 'carla').status_code, 201)

    def test_registro_no_ve_ni_escribe_notas(self):
        self.assertEqual(self.get('/api/notas/', self.registro).status_code, 403)
        self.assertEqual(self.anotar(self.registro, 'ana').status_code, 403)

    def test_rechaza_texto_vacio(self):
        respuesta = self.anotar(self.laura, 'ana', texto='   ')
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('texto', respuesta.data)

    def test_cada_staff_ve_las_notas_de_su_grupo(self):
        self.anotar(self.laura, 'ana')
        self.anotar(self.pedro, 'beto')
        self.anotar(self.admin, 'beto')
        self.assertEqual(self.get('/api/notas/', self.laura).data['count'], 1)
        self.assertEqual(self.get('/api/notas/', self.pedro).data['count'], 2)
        self.assertEqual(self.get('/api/notas/').data['count'], 3)

    def test_filtra_por_persona_e_inscripcion(self):
        self.anotar(self.admin, 'ana')
        self.anotar(self.admin, 'beto')
        por_persona = self.get(f'/api/notas/?persona={self.personas["ana"].id}')
        self.assertEqual([n['inscripcion'] for n in por_persona.data['results']], [self.inscripciones['ana'].id])
        por_inscripcion = self.get(f'/api/notas/?inscripcion={self.inscripciones["beto"].id}')
        self.assertEqual(por_inscripcion.data['count'], 1)

    def test_solo_el_autor_o_el_administrador_eliminan(self):
        nota = self.anotar(self.laura, 'ana').data['id']
        Enrollment.objects.filter(pk=self.inscripciones['ana'].pk).update(staff=self.pedro)
        self.assertEqual(self.como(self.pedro).delete(f'/api/notas/{nota}/', HTTP_X_CENTRO='centro-a').status_code, 403)
        self.assertEqual(self.como(self.admin).delete(f'/api/notas/{nota}/', HTTP_X_CENTRO='centro-a').status_code, 204)

    def test_las_notas_cuentan_en_el_grupo(self):
        self.anotar(self.laura, 'ana', tipo='FALTA')
        self.anotar(self.laura, 'ana')
        ana = self.get('/api/mi-grupo/', self.laura).data['results'][0]
        self.assertEqual((ana['notas'], ana['faltas']), (2, 1))

    def test_la_inscripcion_con_notas_no_se_elimina(self):
        self.anotar(self.laura, 'ana')
        respuesta = self.como(self.admin).delete(
            f'/api/enrollments/{self.inscripciones["ana"].id}/', HTTP_X_CENTRO='centro-a',
        )
        self.assertEqual(respuesta.status_code, 400)
        self.assertTrue(NotaObservador.objects.exists())

    def test_no_anota_inscripciones_de_otro_centro(self):
        otro_admin = crear_usuario('otro@example.com')
        otro = crear_centro('centro-b', otro_admin)
        ajena = Enrollment.objects.create(
            tenant=otro, student=crear_usuario('zoe@example.com'), course=self.edicion('Básico B', 2, centro=otro),
        )
        respuesta = self.post('/api/notas/', {'inscripcion': ajena.id, 'texto': 'x'})
        self.assertEqual(respuesta.status_code, 400)
