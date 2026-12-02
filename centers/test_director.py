from centers.models import Conversacion, Course, Enrollment, NotaObservador
from centers.test_estudiante import EstudianteBase
from centers.test_seguimiento import URL as LLAMADAS, en_dias
from tenants.models import Membresia

Rol = Membresia.Rol


class DirectorBase(EstudianteBase):
    """Marcos dirige Básico 5 (Laura con Ana y Beto, Pedro con Carla). Básico 6 es de otro director."""

    def setUp(self):
        super().setUp()
        self.marcos = self.miembro('marcos@example.com', Rol.DIRECTOR)
        Course.objects.filter(pk=self.basico.pk).update(director=self.marcos)
        self.otra = self.edicion('Básico 6', 2)
        _, self.fabio = self.inscrito('fabio@example.com', edicion=self.otra, staff=self.pedro)

    def patch(self, url, data, user=None):
        return self.como(user or self.admin).patch(url, data, format='json', HTTP_X_CENTRO='centro-a')

    def quitar_rol(self):
        Membresia.objects.filter(user=self.marcos, role=Rol.DIRECTOR).update(is_active=False)


class AsignarDirectorTests(DirectorBase):
    def url(self, edicion=None):
        return f'/api/courses/{(edicion or self.otra).id}/'

    def test_el_administrador_asigna_el_director(self):
        respuesta = self.patch(self.url(), {'director': self.marcos.id})
        self.assertEqual(respuesta.status_code, 200, respuesta.data)
        self.assertEqual(respuesta.data['director'], self.marcos.id)
        self.assertEqual(respuesta.data['director_nombre'], self.marcos.get_full_name() or self.marcos.email)
        self.assertEqual(Course.objects.get(pk=self.otra.pk).director, self.marcos)

    def test_solo_con_el_rol_de_director_activo(self):
        self.assertEqual(self.patch(self.url(), {'director': self.laura.id}).status_code, 400)
        self.quitar_rol()
        self.assertEqual(self.patch(self.url(), {'director': self.marcos.id}).status_code, 400)

    def test_se_puede_quitar(self):
        self.assertEqual(self.patch(self.url(self.basico), {'director': None}).status_code, 200)
        self.assertIsNone(Course.objects.get(pk=self.basico.pk).director)

    def test_el_director_no_cambia_ediciones_ni_programas_ni_el_equipo(self):
        self.assertEqual(self.patch(self.url(self.basico), {'name': 'Otro'}, self.marcos).status_code, 403)
        self.assertEqual(self.patch(self.url(), {'director': self.marcos.id}, self.marcos).status_code, 403)
        self.assertEqual(self.get('/api/programs/', self.marcos).status_code, 200)
        self.assertEqual(self.post('/api/programs/', {'name': 'X'}, self.marcos).status_code, 403)
        self.assertEqual(self.get('/api/miembros/', self.marcos).status_code, 403)
        self.assertEqual(self.post(f'/api/courses/{self.basico.id}/entrenador/', {}, self.marcos).status_code, 403)


class OficinaTests(DirectorBase):
    def test_registra_personas_inscripciones_y_pagos(self):
        respuesta = self.post('/api/personas/', {
            'nombre': 'Gina Ruiz', 'email': 'gina@example.com', 'celular': '3001234567',
        }, self.marcos)
        self.assertEqual(respuesta.status_code, 201, respuesta.data)
        Enrollment.objects.filter(pk=self.fabio.pk).update(valor=5000)
        pago = {'inscripcion': self.fabio.id, 'valor': 1000, 'medio': 'EFECTIVO'}
        self.assertEqual(self.post('/api/pagos/', pago, self.marcos).status_code, 201)
        self.assertEqual(self.get('/api/prospectos/', self.marcos).status_code, 200)
        self.assertEqual(self.get('/api/enrollments/', self.marcos).status_code, 200)


class GruposDeSusEdicionesTests(DirectorBase):
    def test_asigna_y_reparte_en_su_edicion(self):
        url = f'/api/courses/{self.basico.id}/'
        datos = {'inscripciones': [self.inscripciones['dario'].id], 'staff': self.pedro.id}
        self.assertEqual(self.post(f'{url}asignar-staff/', datos, self.marcos).status_code, 200)
        self.assertEqual(Enrollment.objects.get(pk=self.inscripciones['dario'].pk).staff, self.pedro)
        self.assertEqual(self.post(f'{url}repartir-staff/', {'staff': [self.laura.id]}, self.marcos).status_code, 200)
        self.assertEqual(Enrollment.objects.get(pk=self.inscripciones['elena'].pk).staff, self.laura)

    def test_en_otras_ediciones_solo_consulta(self):
        url = f'/api/courses/{self.otra.id}/'
        self.assertEqual(self.get(f'{url}grupos/', self.marcos).status_code, 200)
        datos = {'inscripciones': [self.fabio.id], 'staff': self.laura.id}
        self.assertEqual(self.post(f'{url}asignar-staff/', datos, self.marcos).status_code, 403)
        self.assertEqual(self.post(f'{url}repartir-staff/', {'staff': [self.laura.id]}, self.marcos).status_code, 403)

    def test_sin_el_rol_activo_deja_de_gestionar(self):
        self.quitar_rol()
        datos = {'inscripciones': [self.inscripciones['dario'].id], 'staff': self.pedro.id}
        self.assertIn(self.post(f'/api/courses/{self.basico.id}/asignar-staff/', datos, self.marcos).status_code, (403, 404))
        self.assertIn(self.get('/api/notas/', self.marcos).status_code, (403, 404))


class SeguimientoDeSusEdicionesTests(DirectorBase):
    def test_ve_y_escribe_notas_solo_de_sus_ediciones(self):
        NotaObservador.objects.create(tenant=self.centro, inscripcion=self.fabio, autor=self.pedro, texto='Otra')
        NotaObservador.objects.create(tenant=self.centro, inscripcion=self.ana, autor=self.laura, texto='Suya')
        notas = self.get('/api/notas/', self.marcos).data['results']
        self.assertEqual([n['texto'] for n in notas], ['Suya'])
        nota = {'inscripcion': self.inscripciones['carla'].id, 'texto': 'Va bien'}
        self.assertEqual(self.post('/api/notas/', nota, self.marcos).status_code, 201)
        self.assertEqual(self.post('/api/notas/', {'inscripcion': self.fabio.id, 'texto': 'x'}, self.marcos).status_code, 403)

    def test_ve_y_agenda_llamadas_solo_de_sus_ediciones(self):
        self.llamada('ana')
        self.llamada('carla')
        self.inscripciones['fabio'] = self.fabio
        self.llamada('fabio')
        self.assertEqual(len(self.get(LLAMADAS, self.marcos).data), 2)
        datos = {'inscripcion': self.ana.id, 'fecha_hora': en_dias(3).isoformat()}
        self.assertEqual(self.post(LLAMADAS, datos, self.marcos).status_code, 201)
        datos['inscripcion'] = self.fabio.id
        self.assertEqual(self.post(LLAMADAS, datos, self.marcos).status_code, 403)

    def test_lee_los_mensajes_de_sus_ediciones_pero_no_escribe(self):
        for user in (self.laura, self.pedro):
            self.get('/api/conversaciones/', user)
        cursos = {c['course'] for c in self.get('/api/conversaciones/?todas=1', self.marcos).data}
        self.assertEqual(cursos, {self.basico.id})
        directa = Conversacion.objects.get(tipo=Conversacion.Tipo.DIRECTA, inscripcion=self.ana)
        url = f'/api/conversaciones/{directa.id}/mensajes/'
        self.assertEqual(self.get(url, self.marcos).status_code, 200)
        self.assertEqual(self.post(url, {'texto': 'Hola'}, self.marcos).status_code, 403)
        ajena = Conversacion.objects.get(tipo=Conversacion.Tipo.DIRECTA, inscripcion=self.fabio)
        self.assertEqual(self.get(f'/api/conversaciones/{ajena.id}/mensajes/', self.marcos).status_code, 403)

    def test_ve_la_rueda_solo_de_personas_de_sus_ediciones(self):
        ana = self.ana_user.personas.get()
        fabio = self.fabio.student.personas.get()
        self.assertEqual(self.get(f'/api/rueda/?persona={ana.id}', self.marcos).status_code, 200)
        self.assertEqual(self.get(f'/api/rueda/?persona={fabio.id}', self.marcos).status_code, 403)
