from datetime import timedelta

from django.utils import timezone

from centers.models import Enrollment, EquipoPL, Fundacion, Legado, Program, RecaudoLegado
from centers.test_grupos import GruposBase
from tenants.models import Membresia
from tenants.tests import crear_centro, crear_usuario


class LegadosBase(GruposBase):
    def setUp(self):
        super().setUp()
        self.pl = self.edicion('PL 5', 1, nivel=Program.Nivel.PL)
        self.en_pl = {
            nombre: Enrollment.objects.create(
                tenant=self.centro, student=self.inscripciones[nombre].student, course=self.pl, estado_pago='COMPLETO',
            )
            for nombre in ('ana', 'beto', 'carla')
        }
        self.fundacion = Fundacion.objects.create(tenant=self.centro, nombre='Joronimo soy muy feliz')

    def crear_equipo(self, nombre='lidera larum pl 5', integrantes=(), user=None):
        datos = {'course': self.pl.id, 'nombre': nombre, 'integrantes': [self.en_pl[n].id for n in integrantes]}
        return self.post('/api/equipos-pl/', datos, user)

    def crear_legado(self, equipo, nombre='Un día alegre'):
        return self.post('/api/legados/', {'equipo': equipo, 'nombre': nombre, 'fundacion': self.fundacion.id})

    def recaudar(self, legado, valor, user=None, **extra):
        return self.post('/api/recaudos-legado/', {'legado': legado, 'valor': valor, **extra}, user)


class EquiposTests(LegadosBase):
    def test_crea_equipo_con_integrantes(self):
        respuesta = self.crear_equipo(integrantes=('ana', 'beto'))
        self.assertEqual(respuesta.status_code, 201, respuesta.data)
        self.assertEqual(sorted(i['nombre'] for i in respuesta.data['integrantes_detalle']), ['Ana', 'Beto'])
        self.assertEqual(respuesta.data['course_name'], 'PL 5')

    def test_solo_en_ediciones_del_pl(self):
        respuesta = self.post('/api/equipos-pl/', {'course': self.basico.id, 'nombre': 'Equipo'})
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('course', respuesta.data)

    def test_nombre_unico_en_la_edicion(self):
        self.crear_equipo()
        self.assertEqual(self.crear_equipo('LIDERA LARUM PL 5').status_code, 400)

    def test_integrantes_de_la_misma_edicion(self):
        datos = {'course': self.pl.id, 'nombre': 'Otro', 'integrantes': [self.inscripciones['ana'].id]}
        self.assertEqual(self.post('/api/equipos-pl/', datos).status_code, 400)

    def test_una_persona_en_un_solo_equipo(self):
        self.crear_equipo('Uno', ('ana',))
        respuesta = self.crear_equipo('Dos', ('ana', 'beto'))
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('Ana', str(respuesta.data['integrantes']))

    def test_cambiar_integrantes(self):
        equipo = self.crear_equipo('Uno', ('ana',)).data
        respuesta = self.como(self.admin).patch(
            f'/api/equipos-pl/{equipo["id"]}/', {'integrantes': [self.en_pl['ana'].id, self.en_pl['carla'].id]},
            format='json', HTTP_X_CENTRO='centro-a',
        )
        self.assertEqual(respuesta.status_code, 200, respuesta.data)
        self.assertEqual(EquipoPL.objects.get().integrantes.count(), 2)

    def test_staff_y_registro_consultan_pero_no_crean(self):
        self.crear_equipo()
        self.assertEqual(len(self.get('/api/equipos-pl/', self.laura).data), 1)
        self.assertEqual(len(self.get(f'/api/equipos-pl/?course={self.pl.id}', self.registro).data), 1)
        self.assertEqual(self.crear_equipo('Otro', user=self.laura).status_code, 403)

    def test_el_estudiante_no_entra(self):
        estudiante = self.inscripciones['ana'].student
        Membresia.objects.create(tenant=self.centro, user=estudiante, role=Membresia.Rol.ESTUDIANTE)
        self.assertEqual(self.get('/api/equipos-pl/', estudiante).status_code, 403)

    def test_equipo_con_legados_no_se_elimina(self):
        equipo = self.crear_equipo().data['id']
        self.crear_legado(equipo)
        respuesta = self.como(self.admin).delete(f'/api/equipos-pl/{equipo}/', HTTP_X_CENTRO='centro-a')
        self.assertEqual(respuesta.status_code, 400)


class LegadosTests(LegadosBase):
    def setUp(self):
        super().setUp()
        self.equipo = self.crear_equipo(integrantes=('ana', 'beto')).data['id']

    def test_un_equipo_hace_varios_legados(self):
        self.assertEqual(self.crear_legado(self.equipo).status_code, 201)
        self.assertEqual(self.crear_legado(self.equipo, 'Segundo legado').status_code, 201)
        legados = self.get(f'/api/legados/?equipo={self.equipo}').data
        self.assertEqual(sorted(l['nombre'] for l in legados), ['Segundo legado', 'Un día alegre'])
        self.assertEqual(legados[0]['fundacion_nombre'], 'Joronimo soy muy feliz')

    def test_recaudos_suman_en_legado_equipo_y_fundacion(self):
        legado = self.crear_legado(self.equipo).data['id']
        ayer = timezone.localdate() - timedelta(days=1)
        self.assertEqual(self.recaudar(legado, 150000, fecha=str(ayer)).status_code, 201)
        respuesta = self.recaudar(legado, 50000, self.registro, nota='Rifa')
        self.assertEqual(respuesta.status_code, 201, respuesta.data)
        self.assertEqual(respuesta.data['fecha'], str(timezone.localdate()))
        self.assertEqual(respuesta.data['registrado_por'], self.registro.id)

        self.assertEqual(self.get(f'/api/legados/{legado}/').data['total_recaudado'], 200000)
        self.assertEqual(self.get(f'/api/equipos-pl/{self.equipo}/').data['total_recaudado'], 200000)
        self.assertEqual(self.get(f'/api/fundaciones/{self.fundacion.id}/').data['total_recaudado'], 200000)
        fechas = [r['fecha'] for r in self.get(f'/api/recaudos-legado/?legado={legado}').data]
        self.assertEqual(fechas, [str(timezone.localdate()), str(ayer)])

    def test_equipo_con_varios_integrantes_no_duplica_el_total(self):
        legado = self.crear_legado(self.equipo).data['id']
        self.recaudar(legado, 1000)
        self.assertEqual(self.get(f'/api/equipos-pl/{self.equipo}/').data['total_recaudado'], 1000)

    def test_recaudo_invalido(self):
        legado = self.crear_legado(self.equipo).data['id']
        self.assertEqual(self.recaudar(legado, 0).status_code, 400)
        manana = timezone.localdate() + timedelta(days=1)
        self.assertEqual(self.recaudar(legado, 1000, fecha=str(manana)).status_code, 400)

    def test_el_staff_no_registra_recaudos(self):
        legado = self.crear_legado(self.equipo).data['id']
        self.assertEqual(self.recaudar(legado, 1000, self.laura).status_code, 403)

    def test_legado_con_recaudos_no_se_elimina(self):
        legado = self.crear_legado(self.equipo).data['id']
        self.recaudar(legado, 1000)
        respuesta = self.como(self.admin).delete(f'/api/legados/{legado}/', HTTP_X_CENTRO='centro-a')
        self.assertEqual(respuesta.status_code, 400)
        self.assertTrue(Legado.objects.exists())

    def test_fundacion_inactiva_no_recibe_legados_nuevos(self):
        Fundacion.objects.filter(pk=self.fundacion.pk).update(activa=False)
        self.assertEqual(self.crear_legado(self.equipo).status_code, 400)

    def test_no_mezcla_centros(self):
        otro = crear_centro('centro-b', crear_usuario('otro@example.com'))
        ajena = Fundacion.objects.create(tenant=otro, nombre='Ajena')
        respuesta = self.post('/api/legados/', {'equipo': self.equipo, 'nombre': 'X', 'fundacion': ajena.id})
        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(self.get('/api/fundaciones/').data[0]['nombre'], 'Joronimo soy muy feliz')
        self.assertEqual(len(self.get('/api/fundaciones/').data), 1)


class FundacionesTests(LegadosBase):
    def test_nombre_unico(self):
        respuesta = self.post('/api/fundaciones/', {'nombre': ' joronimo soy muy feliz '})
        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(self.post('/api/fundaciones/', {'nombre': 'Otra', 'contacto_celular': '3001234567'}).status_code, 201)

    def test_filtra_activas(self):
        Fundacion.objects.create(tenant=self.centro, nombre='Vieja', activa=False)
        self.assertEqual([f['nombre'] for f in self.get('/api/fundaciones/?activa=1').data], ['Joronimo soy muy feliz'])

    def test_fundacion_con_legados_no_se_elimina(self):
        equipo = self.crear_equipo().data['id']
        self.crear_legado(equipo)
        respuesta = self.como(self.admin).delete(f'/api/fundaciones/{self.fundacion.id}/', HTTP_X_CENTRO='centro-a')
        self.assertEqual(respuesta.status_code, 400)
        self.assertFalse(RecaudoLegado.objects.exists())
