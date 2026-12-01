from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from django.test import TestCase
from rest_framework.test import APIClient

from centers.models import Asistencia, Course, DiaEdicion, Enrollment, Persona, Program
from tenants.models import Membresia
from tenants.tests import crear_centro, crear_usuario

Rol = Membresia.Rol
Estado = Enrollment.EstadoPago
BOGOTA = ZoneInfo('America/Bogota')


class AsistenciaBase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = crear_usuario('admin@example.com')
        self.centro = crear_centro('centro-a', self.admin)
        Membresia.objects.create(tenant=self.centro, user=self.admin, role=Rol.ADMIN_CENTRO)
        self.programa = Program.objects.create(
            tenant=self.centro, name='Básico', nivel=Program.Nivel.BASICO, description='-',
            program_type='workshop', duration_hours=24, difficulty_level=1,
        )
        # Viernes 4 de diciembre a las 7 p. m. en Bogotá: ya es sábado en UTC.
        self.basico = Course.objects.create(
            tenant=self.centro, program=self.programa, name='Básico 5', max_students=20,
            start_date=datetime(2026, 12, 4, 19, 0, tzinfo=BOGOTA),
            end_date=datetime(2026, 12, 6, 19, 0, tzinfo=BOGOTA),
        )
        self.client.force_authenticate(self.admin)

    def get(self, url):
        return self.client.get(url, HTTP_X_CENTRO='centro-a')

    def post(self, url, datos=None):
        return self.client.post(url, datos or {}, format='json', HTTP_X_CENTRO='centro-a')

    def como(self, email, rol):
        user = crear_usuario(email)
        Membresia.objects.create(tenant=self.centro, user=user, role=rol)
        self.client.force_authenticate(user)
        return user

    def inscrito(self, email, estado_pago=Estado.COMPLETO, celular='300', **extra):
        user = crear_usuario(email)
        user.first_name, user.last_name = email.split('@')[0].capitalize(), ''
        user.save(update_fields=['first_name', 'last_name'])
        Persona.objects.create(tenant=self.centro, user=user, celular=celular)
        return Enrollment.objects.create(
            tenant=self.centro, student=user, course=self.basico, estado_pago=estado_pago, **extra,
        )

    def generar(self, edicion=None, **datos):
        return self.post(f'/api/courses/{(edicion or self.basico).id}/dias/', datos)


class GenerarDiasTests(AsistenciaBase):
    def test_genera_un_dia_por_fecha_en_hora_de_bogota(self):
        respuesta = self.generar()
        self.assertEqual(respuesta.status_code, 200, respuesta.content)
        self.assertEqual([d['fecha'] for d in respuesta.data], ['2026-12-04', '2026-12-05', '2026-12-06'])
        self.assertEqual([d['numero'] for d in respuesta.data], [1, 2, 3])
        self.assertEqual({d['bloque'] for d in respuesta.data}, {1})

    def test_generar_dos_veces_no_duplica(self):
        self.generar()
        self.assertEqual(len(self.generar().data), 3)

    def test_pl_con_fechas_agrupa_cada_fin_de_semana(self):
        pl = Course.objects.create(
            tenant=self.centro, program=self.programa, name='PL 5', max_students=20,
            start_date=datetime(2027, 1, 8, 8, 0, tzinfo=BOGOTA), end_date=datetime(2027, 2, 21, 19, 0, tzinfo=BOGOTA),
        )
        self.assertIn('fechas', self.generar(pl).data)

        fines = [date(2027, 1, 8) + timedelta(days=21 * f + d) for f in range(3) for d in range(3)]
        respuesta = self.generar(pl, fechas=[f.isoformat() for f in fines])
        self.assertEqual(respuesta.status_code, 200, respuesta.content)
        self.assertEqual([d['bloque'] for d in respuesta.data], [1, 1, 1, 2, 2, 2, 3, 3, 3])
        self.assertEqual(respuesta.data[-1]['numero'], 9)

    def test_borrar_un_dia_renumera(self):
        dias = self.generar().data
        self.assertEqual(self.client.delete(f'/api/dias/{dias[1]["id"]}/', HTTP_X_CENTRO='centro-a').status_code, 204)
        restantes = self.get(f'/api/courses/{self.basico.id}/dias/').data
        self.assertEqual([(d['numero'], d['bloque']) for d in restantes], [(1, 1), (2, 2)])

    def test_no_borra_un_dia_con_llegadas(self):
        dia = self.generar().data[0]
        inscripcion = self.inscrito('ana@example.com')
        self.post(f'/api/dias/{dia["id"]}/marcar/', {'inscripcion': inscripcion.id, 'momento': 'oficina'})
        respuesta = self.client.delete(f'/api/dias/{dia["id"]}/', HTTP_X_CENTRO='centro-a')
        self.assertEqual(respuesta.status_code, 400)

    def test_solo_el_administrador_crea_dias(self):
        self.como('registro@example.com', Rol.REGISTRO)
        self.assertEqual(self.generar().status_code, 403)
        self.assertEqual(self.get(f'/api/courses/{self.basico.id}/dias/').status_code, 200)


class MarcarLlegadaTests(AsistenciaBase):
    def setUp(self):
        super().setUp()
        self.generar()
        self.dia1, self.dia2, _ = DiaEdicion.objects.filter(course=self.basico).order_by('fecha')
        self.ana = self.inscrito('ana@example.com', celular='3101111111')
        self.luis = self.inscrito('luis@example.com', Estado.ACUERDO, celular='3102222222')
        self.sin_pago = self.inscrito('pedro@example.com', Estado.PENDIENTE)

    def marcar(self, dia, inscripcion, momento='oficina', presente=True):
        return self.post(f'/api/dias/{dia.id}/marcar/', {
            'inscripcion': inscripcion.id, 'momento': momento, 'presente': presente,
        })

    def planilla(self, dia):
        return self.get(f'/api/dias/{dia.id}/planilla/').data

    def test_marca_oficina_y_luego_sala_con_quien_marco(self):
        self.assertEqual(self.marcar(self.dia1, self.ana).status_code, 200)
        respuesta = self.marcar(self.dia1, self.ana, 'sala')
        self.assertEqual(respuesta.status_code, 200, respuesta.content)
        ana = next(f for f in respuesta.data['personas'] if f['inscripcion'] == self.ana.id)
        self.assertIsNotNone(ana['llego_oficina'])
        self.assertIsNotNone(ana['entro_sala'])
        self.assertEqual(ana['sala_por'], self.admin.email)

    def test_no_entra_a_sala_sin_pasar_por_oficina(self):
        respuesta = self.marcar(self.dia1, self.ana, 'sala')
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('momento', respuesta.data)

    def test_sin_pago_ni_acuerdo_no_entra(self):
        respuesta = self.marcar(self.dia1, self.sin_pago)
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('inscripcion', respuesta.data)

    def test_con_acuerdo_de_pago_si_entra(self):
        self.assertEqual(self.marcar(self.dia1, self.luis).status_code, 200)

    def test_quitar_una_marca_por_error(self):
        self.marcar(self.dia1, self.ana)
        self.marcar(self.dia1, self.ana, 'sala')
        self.assertIn('momento', self.marcar(self.dia1, self.ana, 'oficina', presente=False).data)
        self.marcar(self.dia1, self.ana, 'sala', presente=False)
        self.marcar(self.dia1, self.ana, 'oficina', presente=False)
        asistencia = Asistencia.objects.get(dia=self.dia1, inscripcion=self.ana)
        self.assertIsNone(asistencia.llego_oficina)
        self.assertIsNone(asistencia.oficina_por)

    def test_el_dia_dos_muestra_quien_falto_con_nombre_y_celular(self):
        self.marcar(self.dia1, self.ana)
        self.marcar(self.dia1, self.luis)
        self.marcar(self.dia2, self.ana)

        planilla = self.planilla(self.dia2)
        self.assertEqual(planilla['resumen'], {
            'esperados': 2, 'en_oficina': 1, 'en_sala': 0, 'faltaron': 1, 'sin_pago': 1,
        })
        self.assertEqual([(f['nombre'], f['celular']) for f in planilla['faltaron']], [('Luis', '3102222222')])
        self.assertEqual(self.planilla(self.dia1)['resumen']['faltaron'], 0)

    def test_quien_no_continuo_no_cuenta_como_falta(self):
        Enrollment.objects.filter(pk=self.luis.pk).update(status='dropped')
        self.assertEqual(self.planilla(self.dia1)['resumen']['esperados'], 1)

    def test_no_marca_inscripciones_de_otra_edicion(self):
        otra = Course.objects.create(
            tenant=self.centro, program=self.programa, name='Básico 6', max_students=20,
            start_date=self.basico.start_date, end_date=self.basico.end_date,
        )
        ajena = Enrollment.objects.create(
            tenant=self.centro, student=crear_usuario('x@example.com'), course=otra, estado_pago=Estado.COMPLETO,
        )
        self.assertIn('inscripcion', self.marcar(self.dia1, ajena).data)

    def test_oficina_y_staff_marcan_la_llegada(self):
        for email, rol in [('registro@example.com', Rol.REGISTRO), ('staff@example.com', Rol.STAFF)]:
            with self.subTest(rol=rol):
                user = self.como(email, rol)
                respuesta = self.marcar(self.dia1, self.ana)
                self.assertEqual(respuesta.status_code, 200, respuesta.content)
                ana = next(f for f in respuesta.data['personas'] if f['inscripcion'] == self.ana.id)
                self.assertEqual(ana['oficina_por'], user.email)

    def test_estudiante_no_marca(self):
        Membresia.objects.create(tenant=self.centro, user=self.ana.student, role=Rol.ESTUDIANTE)
        self.client.force_authenticate(self.ana.student)
        self.assertEqual(self.marcar(self.dia1, self.ana).status_code, 403)

    def test_otro_centro_no_ve_el_dia(self):
        otro_admin = crear_usuario('otro@example.com')
        otro = crear_centro('centro-b', otro_admin)
        Membresia.objects.create(tenant=otro, user=otro_admin, role=Rol.ADMIN_CENTRO)
        self.client.force_authenticate(otro_admin)
        respuesta = self.client.get(f'/api/dias/{self.dia1.id}/planilla/', HTTP_X_CENTRO='centro-b')
        self.assertEqual(respuesta.status_code, 404)
