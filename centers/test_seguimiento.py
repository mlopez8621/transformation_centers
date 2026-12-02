from datetime import datetime, time, timedelta

from django.utils import timezone

from centers.models import Course, DiaEdicion, Enrollment, LlamadaSeguimiento, Program
from centers.seguimiento import fechas_de_la_serie, siguiente_encuentro
from centers.test_grupos import GruposBase

Estado = LlamadaSeguimiento.Estado
URL = '/api/llamadas-seguimiento/'


def en_dias(dias, hora=10):
    fecha = timezone.localdate() + timedelta(days=dias)
    return timezone.make_aware(datetime.combine(fecha, time(hora)))


class SeguimientoBase(GruposBase):
    def setUp(self):
        super().setUp()
        self.asignar(self.laura, 'ana', 'beto')
        self.asignar(self.pedro, 'carla')
        self.ana = self.inscripciones['ana']

    def llamada(self, nombre='ana', dias=2, staff=None, **extra):
        inscripcion = self.inscripciones[nombre]
        return LlamadaSeguimiento.objects.create(
            tenant=self.centro, inscripcion=inscripcion, staff=staff or inscripcion.staff,
            fecha_hora=en_dias(dias), **extra,
        )

    def patch(self, url, data, user=None):
        return self.como(user or self.admin).patch(url, data, format='json', HTTP_X_CENTRO='centro-a')


class SiguienteEncuentroTests(SeguimientoBase):
    def test_sin_encuentro_agendado(self):
        self.assertIsNone(siguiente_encuentro(self.ana))

    def test_la_siguiente_edicion_del_nivel_que_sigue(self):
        Course.objects.create(
            tenant=self.centro, program=self.programas[Program.Nivel.AVANZADO], name='Avanzado 3', max_students=20,
            start_date=en_dias(20), end_date=en_dias(23),
        )
        self.assertEqual(siguiente_encuentro(self.ana), timezone.localdate() + timedelta(days=20))

    def test_el_siguiente_fin_de_semana_de_la_misma_edicion(self):
        DiaEdicion.objects.create(tenant=self.centro, course=self.basico, numero=4, fecha=timezone.localdate() + timedelta(days=12))
        self.assertEqual(siguiente_encuentro(self.ana), timezone.localdate() + timedelta(days=12))

    def test_fechas_de_la_serie_en_los_dias_pedidos(self):
        lunes = timezone.localdate() - timedelta(days=timezone.localdate().weekday()) + timedelta(weeks=1)
        fechas = fechas_de_la_serie(lunes, lunes + timedelta(weeks=2), {0, 3}, time(19, 30))
        self.assertEqual([f.date() - lunes for f in fechas], [timedelta(days=d) for d in (0, 3, 7, 10)])
        self.assertTrue(all(timezone.localtime(f).time() == time(19, 30) for f in fechas))


class LlamadasApiTests(SeguimientoBase):
    def test_el_staff_agenda_a_su_estudiante(self):
        respuesta = self.post(URL, {'inscripcion': self.ana.id, 'fecha_hora': en_dias(3).isoformat()}, self.laura)
        self.assertEqual(respuesta.status_code, 201, respuesta.data)
        self.assertEqual(respuesta.data['staff'], self.laura.id)
        self.assertEqual(respuesta.data['estado'], Estado.PROGRAMADA)
        self.assertEqual(respuesta.data['celular'], '300')

    def test_el_staff_no_agenda_fuera_de_su_grupo(self):
        datos = {'inscripcion': self.inscripciones['carla'].id, 'fecha_hora': en_dias(3).isoformat()}
        self.assertEqual(self.post(URL, datos, self.laura).status_code, 403)

    def test_no_agenda_en_el_pasado(self):
        respuesta = self.post(URL, {'inscripcion': self.ana.id, 'fecha_hora': en_dias(-1).isoformat()})
        self.assertEqual(respuesta.status_code, 400)

    def test_registro_no_ve_el_calendario(self):
        self.assertEqual(self.get(URL, self.registro).status_code, 403)

    def test_cada_staff_ve_sus_llamadas(self):
        self.llamada('ana')
        self.llamada('carla')
        self.assertEqual(len(self.get(URL, self.laura).data), 1)
        self.assertEqual(len(self.get(URL).data), 2)

    def test_filtra_por_semana(self):
        self.llamada('ana', dias=1)
        self.llamada('beto', dias=9)
        desde = timezone.localdate().isoformat()
        hasta = (timezone.localdate() + timedelta(days=7)).isoformat()
        respuesta = self.get(f'{URL}?desde={desde}&hasta={hasta}', self.laura)
        self.assertEqual([l['estudiante_nombre'] for l in respuesta.data], ['Ana'])
        self.assertEqual(self.get(f'{URL}?desde=ayer').status_code, 400)

    def test_marcar_realizada_o_no(self):
        llamada = self.llamada()
        respuesta = self.patch(f'{URL}{llamada.id}/', {'estado': Estado.REALIZADA, 'nota': 'Va bien'}, self.laura)
        self.assertEqual(respuesta.status_code, 200, respuesta.data)
        self.assertEqual(respuesta.data['estado_nombre'], 'Realizada')

    def test_solo_se_mueve_si_esta_programada(self):
        llamada = self.llamada(estado=Estado.NO_REALIZADA)
        respuesta = self.patch(f'{URL}{llamada.id}/', {'fecha_hora': en_dias(5).isoformat()})
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('fecha_hora', respuesta.data)

    def test_reprogramar_la_que_no_se_hizo(self):
        llamada = self.llamada(estado=Estado.NO_REALIZADA)
        respuesta = self.post(f'{URL}{llamada.id}/reprogramar/', {'fecha_hora': en_dias(4).isoformat()}, self.laura)
        self.assertEqual(respuesta.status_code, 201, respuesta.data)
        self.assertEqual(respuesta.data['reprogramada_desde'], llamada.id)
        self.assertEqual(respuesta.data['estado'], Estado.PROGRAMADA)
        original = self.get(f'{URL}{llamada.id}/').data
        self.assertEqual((original['estado'], original['reprogramada_en']), (Estado.NO_REALIZADA, respuesta.data['id']))

        otra = self.post(f'{URL}{llamada.id}/reprogramar/', {'fecha_hora': en_dias(6).isoformat()})
        self.assertEqual(otra.status_code, 400)
        cambio = self.patch(f'{URL}{llamada.id}/', {'estado': Estado.REALIZADA})
        self.assertEqual(cambio.status_code, 400)

    def test_no_reprograma_una_programada(self):
        llamada = self.llamada()
        self.assertEqual(self.post(f'{URL}{llamada.id}/reprogramar/', {'fecha_hora': en_dias(4).isoformat()}).status_code, 400)

    def test_solo_se_eliminan_las_programadas(self):
        hecha = self.llamada(estado=Estado.REALIZADA)
        pendiente = self.llamada(dias=4, creada_por=self.laura)
        cliente = self.como(self.laura)
        self.assertEqual(cliente.delete(f'{URL}{hecha.id}/', HTTP_X_CENTRO='centro-a').status_code, 400)
        self.assertEqual(cliente.delete(f'{URL}{pendiente.id}/', HTTP_X_CENTRO='centro-a').status_code, 204)

    def test_la_inscripcion_no_cambia(self):
        llamada = self.llamada()
        respuesta = self.patch(f'{URL}{llamada.id}/', {'inscripcion': self.inscripciones['beto'].id})
        self.assertEqual(respuesta.status_code, 400)


class ProgramarSerieTests(SeguimientoBase):
    def test_dos_por_semana_hasta_el_siguiente_encuentro(self):
        Course.objects.create(
            tenant=self.centro, program=self.programas[Program.Nivel.AVANZADO], name='Avanzado 3', max_students=20,
            start_date=en_dias(15), end_date=en_dias(18),
        )
        respuesta = self.post(f'{URL}programar/', {'inscripcion': self.ana.id, 'hora': '19:00'}, self.laura)
        self.assertEqual(respuesta.status_code, 201, respuesta.data)
        self.assertEqual(respuesta.data['hasta'], timezone.localdate() + timedelta(days=15))
        llamadas = LlamadaSeguimiento.objects.filter(inscripcion=self.ana)
        self.assertIn(llamadas.count(), (4, 5))
        self.assertTrue(all(timezone.localtime(l.fecha_hora).weekday() in (0, 3) for l in llamadas))
        self.assertTrue(all(l.staff == self.laura for l in llamadas))

    def test_sin_encuentro_son_cuatro_semanas(self):
        respuesta = self.post(f'{URL}programar/', {'inscripcion': self.ana.id, 'hora': '08:00', 'dias_semana': [1, 4]})
        self.assertEqual(respuesta.status_code, 201)
        self.assertEqual(len(respuesta.data['llamadas']), 8)

    def test_no_duplica_si_se_programa_dos_veces(self):
        datos = {'inscripcion': self.ana.id, 'hora': '08:00'}
        self.post(f'{URL}programar/', datos)
        segunda = self.post(f'{URL}programar/', datos)
        self.assertEqual(segunda.data['llamadas'], [])
        self.assertEqual(LlamadaSeguimiento.objects.filter(inscripcion=self.ana).count(), 8)

    def test_rango_vacio(self):
        manana = timezone.localdate() + timedelta(days=1)
        datos = {'inscripcion': self.ana.id, 'hora': '08:00', 'desde': manana.isoformat(), 'hasta': manana.isoformat()}
        self.assertEqual(self.post(f'{URL}programar/', datos).status_code, 400)

    def test_el_staff_no_programa_fuera_de_su_grupo(self):
        datos = {'inscripcion': self.inscripciones['carla'].id, 'hora': '08:00'}
        self.assertEqual(self.post(f'{URL}programar/', datos, self.laura).status_code, 403)
        self.assertFalse(LlamadaSeguimiento.objects.exists())

    def test_rechaza_inscripcion_retirada(self):
        Enrollment.objects.filter(pk=self.ana.pk).update(status='dropped')
        self.assertEqual(self.post(f'{URL}programar/', {'inscripcion': self.ana.id, 'hora': '08:00'}).status_code, 400)
