from centers.models import Enrollment, PiezasAvanzado, Program
from centers.test_estudiante import EstudianteBase
from tenants.models import Membresia

URL = '/api/piezas-avanzado/'


class PiezasBase(EstudianteBase):
    def setUp(self):
        super().setUp()
        self.avanzado = self.edicion('Avanzado 3', 1, nivel=Program.Nivel.AVANZADO)
        self.ana_avanzado = Enrollment.objects.create(
            tenant=self.centro, student=self.ana_user, course=self.avanzado, estado_pago='COMPLETO', staff=self.laura,
        )

    def guardar(self, user, inscripcion=None, **campos):
        datos = {'inscripcion': (inscripcion or self.ana_avanzado).id, **campos}
        return self.post(URL, datos, user)


class PiezasTests(PiezasBase):
    def test_el_staff_completa_y_corrige(self):
        respuesta = self.guardar(self.laura, contrato_empoderante='Me comprometo a...')
        self.assertEqual(respuesta.status_code, 201, respuesta.data)
        respuesta = self.guardar(self.laura, contrato_empoderante='Me comprometo, corregido', cancion_cuna='Duérmete')
        self.assertEqual(PiezasAvanzado.objects.count(), 1)
        piezas = PiezasAvanzado.objects.get()
        self.assertEqual((piezas.contrato_empoderante, piezas.cancion_cuna), ('Me comprometo, corregido', 'Duérmete'))
        self.assertEqual(respuesta.data['actualizado_por'], self.laura.id)

    def test_editar_con_patch(self):
        piezas = self.guardar(self.laura, estiramiento='uno').data
        respuesta = self.como(self.laura).patch(f'{URL}{piezas["id"]}/', {'estiramiento': 'dos'}, format='json', HTTP_X_CENTRO='centro-a')
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['estiramiento'], 'dos')

    def test_solo_en_el_avanzado(self):
        respuesta = self.guardar(self.laura, inscripcion=self.ana, estiramiento='x')
        self.assertEqual(respuesta.status_code, 400)

    def test_el_staff_no_escribe_fuera_de_su_grupo(self):
        self.assertEqual(self.guardar(self.pedro, estiramiento='x').status_code, 403)

    def test_el_estudiante_las_ve_pero_no_las_escribe(self):
        self.guardar(self.laura, cancion_estiramiento='Vuela alto')
        self.assertEqual(self.guardar(self.ana_user, estiramiento='x').status_code, 403)
        respuesta = self.get(URL, self.ana_user)
        self.assertEqual([p['cancion_estiramiento'] for p in respuesta.data], ['Vuela alto'])
        inicio = self.get('/api/estudiante/', self.ana_user).data
        avanzado = next(i for i in inicio['inscripciones'] if i['id'] == self.ana_avanzado.id)
        self.assertEqual(avanzado['piezas']['cancion_estiramiento'], 'Vuela alto')

    def test_otro_estudiante_no_las_ve(self):
        self.guardar(self.laura, estiramiento='x')
        beto = self.inscripciones['beto'].student
        self.assertEqual(self.get(URL, beto).data, [])

    def test_registro_no_las_ve(self):
        Membresia.objects.filter(user=self.registro).update(role=Membresia.Rol.REGISTRO)
        self.assertEqual(self.get(URL, self.registro).status_code, 403)

    def test_el_grupo_indica_el_nivel(self):
        filas = self.get(f'/api/mi-grupo/?course={self.avanzado.id}', self.laura).data['results']
        self.assertEqual([f['nivel'] for f in filas], [Program.Nivel.AVANZADO])
