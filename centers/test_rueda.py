from centers.models import AspectoRueda, EvaluacionRueda
from centers.test_estudiante import EstudianteBase

URL = '/api/rueda/'


class RuedaBase(EstudianteBase):
    def setUp(self):
        super().setUp()
        self.aspectos = list(AspectoRueda.del_centro(self.centro))
        self.persona_ana = self.personas['ana']

    def puntajes(self, valor=5):
        return [{'aspecto': a.id, 'valor': valor} for a in self.aspectos]


class AspectosTests(RuedaBase):
    def test_el_centro_empieza_con_ocho_aspectos(self):
        respuesta = self.get('/api/aspectos-rueda/', self.ana_user)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(len(respuesta.data), 8)
        self.assertEqual(respuesta.data[0]['nombre'], 'Salud')

    def test_el_administrador_agrega_y_no_repite(self):
        self.assertEqual(self.post('/api/aspectos-rueda/', {'nombre': 'Recreación', 'orden': 9}).status_code, 201)
        self.assertEqual(self.post('/api/aspectos-rueda/', {'nombre': 'salud'}).status_code, 400)

    def test_solo_el_administrador_cambia_la_lista(self):
        self.assertEqual(self.post('/api/aspectos-rueda/', {'nombre': 'Otro'}, self.laura).status_code, 403)

    def test_un_aspecto_usado_no_se_borra(self):
        self.post(f'{URL}evaluaciones/', {'puntajes': self.puntajes()}, self.ana_user)
        respuesta = self.como(self.admin).delete(f'/api/aspectos-rueda/{self.aspectos[0].id}/', HTTP_X_CENTRO='centro-a')
        self.assertEqual(respuesta.status_code, 400)


class RuedaDelEstudianteTests(RuedaBase):
    def test_escribe_su_carta_de_logros(self):
        datos = {'declaraciones': [{'aspecto': self.aspectos[0].id, 'texto': 'Corro 5 km cada semana'}]}
        respuesta = self.post(f'{URL}carta/', datos, self.ana_user)
        self.assertEqual(respuesta.status_code, 200, respuesta.data)
        self.assertEqual(respuesta.data['carta'][0]['texto'], 'Corro 5 km cada semana')
        self.assertEqual(respuesta.data['carta'][1]['texto'], '')

        datos['declaraciones'][0]['texto'] = ''
        respuesta = self.post(f'{URL}carta/', datos, self.ana_user)
        self.assertEqual(respuesta.data['carta'][0]['texto'], '')

    def test_puntua_y_conserva_las_anteriores(self):
        self.post(f'{URL}evaluaciones/', {'puntajes': self.puntajes(4)}, self.ana_user)
        respuesta = self.post(f'{URL}evaluaciones/', {'puntajes': self.puntajes(8)}, self.ana_user)
        self.assertEqual(respuesta.status_code, 201)
        evaluaciones = respuesta.data['evaluaciones']
        self.assertEqual(len(evaluaciones), 2)
        self.assertEqual(evaluaciones[0]['puntajes'][self.aspectos[0].id], 8)
        self.assertEqual(evaluaciones[1]['puntajes'][self.aspectos[0].id], 4)

    def test_debe_puntuar_todos_los_aspectos(self):
        respuesta = self.post(f'{URL}evaluaciones/', {'puntajes': self.puntajes()[:3]}, self.ana_user)
        self.assertEqual(respuesta.status_code, 400)
        self.assertFalse(EvaluacionRueda.objects.exists())

    def test_el_puntaje_va_de_0_a_10(self):
        puntajes = self.puntajes()
        puntajes[0]['valor'] = 11
        self.assertEqual(self.post(f'{URL}evaluaciones/', {'puntajes': puntajes}, self.ana_user).status_code, 400)

    def test_no_acepta_aspectos_inactivos_ni_repetidos(self):
        inactivo = AspectoRueda.objects.create(tenant=self.centro, nombre='Viejo', activo=False)
        datos = {'declaraciones': [{'aspecto': inactivo.id, 'texto': 'x'}]}
        self.assertEqual(self.post(f'{URL}carta/', datos, self.ana_user).status_code, 400)
        repetido = self.puntajes() + [{'aspecto': self.aspectos[0].id, 'valor': 1}]
        self.assertEqual(self.post(f'{URL}evaluaciones/', {'puntajes': repetido}, self.ana_user).status_code, 400)

    def test_no_ve_la_rueda_de_otra_persona(self):
        respuesta = self.get(f'{URL}?persona={self.personas["beto"].id}', self.ana_user)
        self.assertEqual(respuesta.status_code, 403)


class RuedaDelGrupoTests(RuedaBase):
    def test_el_staff_ve_la_de_su_grupo(self):
        self.post(f'{URL}evaluaciones/', {'puntajes': self.puntajes()}, self.ana_user)
        respuesta = self.get(f'{URL}?persona={self.persona_ana.id}', self.laura)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(len(respuesta.data['evaluaciones']), 1)

    def test_el_staff_no_ve_fuera_de_su_grupo(self):
        self.assertEqual(self.get(f'{URL}?persona={self.persona_ana.id}', self.pedro).status_code, 403)

    def test_el_staff_puntua_por_su_estudiante(self):
        datos = {'persona': self.persona_ana.id, 'puntajes': self.puntajes(6)}
        self.assertEqual(self.post(f'{URL}evaluaciones/', datos, self.laura).status_code, 201)
        self.assertEqual(EvaluacionRueda.objects.get().registrada_por, self.laura)

    def test_registro_no_ve_ruedas(self):
        self.assertEqual(self.get(f'{URL}?persona={self.persona_ana.id}', self.registro).status_code, 403)

    def test_sin_persona_el_staff_recibe_error(self):
        self.assertEqual(self.get(URL, self.laura).status_code, 400)

    def test_persona_de_otro_centro(self):
        self.assertEqual(self.get(f'{URL}?persona=99999').status_code, 404)
