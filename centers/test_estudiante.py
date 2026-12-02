from rest_framework.test import APIClient

from centers.models import LlamadaSeguimiento, NotaObservador, Pago
from centers.test_seguimiento import SeguimientoBase, en_dias
from tenants.models import Membresia
from tenants.tests import crear_centro, crear_usuario
from users.models import TokenSesion

Rol = Membresia.Rol
Estado = LlamadaSeguimiento.Estado


class EstudianteBase(SeguimientoBase):
    def setUp(self):
        super().setUp()
        self.ana_user = self.ana.student
        Membresia.objects.create(tenant=self.centro, user=self.ana_user, role=Rol.ESTUDIANTE)
        Membresia.objects.create(tenant=self.centro, user=self.inscripciones['beto'].student, role=Rol.ESTUDIANTE)
        self.laura.phone = '3201112233'
        self.laura.save()


class InicioEstudianteTests(EstudianteBase):
    def test_ve_sus_entrenamientos_con_su_pago_y_su_staff(self):
        self.ana.valor = 500
        self.ana.save()
        Pago.objects.create(tenant=self.centro, inscripcion=self.ana, medio='EFECTIVO', valor=200)
        respuesta = self.get('/api/estudiante/', self.ana_user)
        self.assertEqual(respuesta.status_code, 200)
        inscripcion = respuesta.data['inscripciones'][0]
        self.assertEqual((inscripcion['valor'], inscripcion['pagado'], inscripcion['saldo']), (500, 200, 300))
        self.assertEqual(inscripcion['staff'], {'nombre': self.laura.get_full_name(), 'celular': '3201112233'})

    def test_ve_sus_llamadas_pendientes_y_las_recientes(self):
        self.llamada('ana', dias=3)
        self.llamada('ana', dias=-2, estado=Estado.REALIZADA)
        self.llamada('beto', dias=3)
        datos = self.get('/api/estudiante/', self.ana_user).data
        self.assertEqual(len(datos['proximas_llamadas']), 1)
        self.assertEqual(datos['proximas_llamadas'][0]['staff']['nombre'], self.laura.get_full_name())
        self.assertEqual([l['estado'] for l in datos['llamadas_recientes']], [Estado.REALIZADA])

    def test_no_ve_notas_del_staff(self):
        NotaObservador.objects.create(tenant=self.centro, inscripcion=self.ana, texto='Secreto', autor=self.laura)
        respuesta = self.get('/api/estudiante/', self.ana_user)
        self.assertNotIn('Secreto', str(respuesta.data))
        self.assertEqual(self.get('/api/notas/', self.ana_user).status_code, 403)
        self.assertEqual(self.get('/api/llamadas-seguimiento/', self.ana_user).status_code, 403)

    def test_solo_es_para_estudiantes(self):
        self.assertEqual(self.get('/api/estudiante/', self.laura).status_code, 403)

    def test_no_ve_otro_centro(self):
        otro = crear_centro('centro-b', crear_usuario('otro@example.com'))
        self.assertEqual(self.get('/api/estudiante/', self.ana_user, centro=otro.slug).status_code, 404)


class DarAccesoTests(EstudianteBase):
    def url(self, nombre='ana'):
        return f'/api/personas/{self.personas[nombre].id}/acceso/'

    def test_registro_genera_una_clave_con_la_que_entra(self):
        respuesta = self.post(self.url(), {}, self.registro)
        self.assertEqual(respuesta.status_code, 200, respuesta.data)
        login = APIClient().post('/api/auth/login/', {'email': 'ana@example.com', 'password': respuesta.data['clave']}, format='json')
        self.assertEqual(login.status_code, 200)
        self.assertEqual([m['rol'] for m in login.data['membresias']], [Rol.ESTUDIANTE])

    def test_crea_la_membresia_si_no_existe(self):
        respuesta = self.post(self.url('carla'), {})
        self.assertEqual(respuesta.status_code, 200)
        self.assertTrue(self.inscripciones['carla'].student.tiene_rol(self.centro, Rol.ESTUDIANTE))

    def test_no_cambia_la_clave_de_quien_tiene_otro_rol(self):
        Membresia.objects.create(tenant=self.centro, user=self.ana_user, role=Rol.STAFF)
        self.assertEqual(self.post(self.url(), {}).status_code, 400)

    def test_cierra_las_sesiones_anteriores(self):
        TokenSesion.crear(self.ana_user)
        self.post(self.url(), {})
        self.assertFalse(TokenSesion.objects.filter(user=self.ana_user).exists())

    def test_staff_no_da_acceso(self):
        self.assertEqual(self.post(self.url(), {}, self.laura).status_code, 403)


class CambiarClaveTests(EstudianteBase):
    def test_cambia_la_clave_y_conserva_la_sesion_actual(self):
        self.ana_user.set_password('vieja-clave-123')
        self.ana_user.save()
        _, clave_actual = TokenSesion.crear(self.ana_user)
        TokenSesion.crear(self.ana_user)
        cliente = APIClient()
        cliente.credentials(HTTP_AUTHORIZATION=f'Token {clave_actual}')
        respuesta = cliente.post('/api/auth/cambiar-clave/', {'actual': 'vieja-clave-123', 'nueva': 'Nueva-Clave-2026'}, format='json')
        self.assertEqual(respuesta.status_code, 204)
        self.ana_user.refresh_from_db()
        self.assertTrue(self.ana_user.check_password('Nueva-Clave-2026'))
        self.assertEqual(TokenSesion.objects.filter(user=self.ana_user).count(), 1)
        self.assertEqual(cliente.get('/api/auth/me/').status_code, 200)

    def test_exige_la_clave_actual(self):
        self.ana_user.set_password('vieja-clave-123')
        self.ana_user.save()
        respuesta = self.como(self.ana_user).post('/api/auth/cambiar-clave/', {'actual': 'otra', 'nueva': 'Nueva-Clave-2026'}, format='json')
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('actual', respuesta.data)

    def test_rechaza_una_clave_debil(self):
        self.ana_user.set_password('vieja-clave-123')
        self.ana_user.save()
        respuesta = self.como(self.ana_user).post('/api/auth/cambiar-clave/', {'actual': 'vieja-clave-123', 'nueva': '123'}, format='json')
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('nueva', respuesta.data)
