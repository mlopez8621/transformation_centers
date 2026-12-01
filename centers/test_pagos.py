from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from centers.models import Course, Enrollment, Pago
from tenants.models import Membresia
from tenants.tests import crear_centro, crear_edicion, crear_usuario

Rol = Membresia.Rol
Estado = Enrollment.EstadoPago


class PagosBase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = crear_usuario('admin@example.com')
        self.centro = crear_centro('centro-a', self.admin)
        self.otro_centro = crear_centro('centro-b', crear_usuario('otro@example.com'))
        Membresia.objects.create(tenant=self.centro, user=self.admin, role=Rol.ADMIN_CENTRO)
        self.edicion = crear_edicion(self.centro)
        Course.objects.filter(pk=self.edicion.pk).update(valor=1_500_000)
        self.client.force_authenticate(self.admin)
        respuesta = self.post('/api/enrollments/', {
            'course': self.edicion.id, 'new_student_name': 'Julián', 'new_student_email': 'julian@example.com',
        })
        self.inscripcion = Enrollment.objects.get(pk=respuesta.data['id'])

    def como(self, email, rol):
        user = crear_usuario(email)
        Membresia.objects.create(tenant=self.centro, user=user, role=rol)
        self.client.force_authenticate(user)
        return user

    def get(self, url):
        return self.client.get(url, HTTP_X_CENTRO='centro-a')

    def post(self, url, datos):
        return self.client.post(url, datos, format='json', HTTP_X_CENTRO='centro-a')

    def patch(self, url, datos):
        return self.client.patch(url, datos, format='json', HTTP_X_CENTRO='centro-a')

    def delete(self, url):
        return self.client.delete(url, HTTP_X_CENTRO='centro-a')

    def pagar(self, valor, medio='EFECTIVO', **extra):
        return self.post('/api/pagos/', {'inscripcion': self.inscripcion.id, 'valor': valor, 'medio': medio, **extra})

    def inscripcion_api(self):
        return self.get(f'/api/enrollments/{self.inscripcion.id}/').data


class EstadoDePagoTests(PagosBase):
    def test_la_inscripcion_toma_el_valor_de_la_edicion_y_empieza_pendiente(self):
        datos = self.inscripcion_api()
        self.assertEqual(datos['valor'], 1_500_000)
        self.assertEqual((datos['pagado'], datos['saldo']), (0, 1_500_000))
        self.assertEqual(datos['estado_pago'], Estado.PENDIENTE)
        self.assertFalse(datos['puede_ingresar'])

    def test_un_abono_deja_acuerdo_de_pago(self):
        respuesta = self.pagar(500_000, 'DATAFONO', nota='Voucher 123')
        self.assertEqual(respuesta.status_code, 201, respuesta.content)
        self.assertEqual(respuesta.data['registrado_por'], self.admin.email)
        self.assertEqual(respuesta.data['medio_nombre'], 'Datáfono')

        datos = self.inscripcion_api()
        self.assertEqual((datos['pagado'], datos['saldo']), (500_000, 1_000_000))
        self.assertEqual(datos['estado_pago'], Estado.ACUERDO)
        self.assertTrue(datos['puede_ingresar'])

    def test_varios_abonos_hasta_completar(self):
        self.pagar(500_000)
        self.pagar(400_000, 'TRANSFERENCIA')
        self.pagar(600_000, 'DATAFONO')
        datos = self.inscripcion_api()
        self.assertEqual((datos['pagado'], datos['saldo']), (1_500_000, 0))
        self.assertEqual(datos['estado_pago'], Estado.COMPLETO)

    def test_no_acepta_pagar_mas_del_saldo(self):
        self.pagar(1_000_000)
        respuesta = self.pagar(600_000)
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('valor', respuesta.data)
        self.assertEqual(Pago.objects.count(), 1)

    def test_rechaza_valor_cero_medio_invalido_y_fecha_futura(self):
        self.assertIn('valor', self.pagar(0).data)
        self.assertIn('medio', self.pagar(1000, 'BITCOIN').data)
        futura = (timezone.now() + timedelta(days=1)).isoformat()
        self.assertIn('fecha', self.pagar(1000, fecha=futura).data)

    def test_guarda_la_fecha_del_cobro_ya_ocurrido(self):
        ayer = timezone.now() - timedelta(days=1)
        respuesta = self.pagar(1000, fecha=ayer.isoformat())
        self.assertEqual(respuesta.status_code, 201, respuesta.content)
        self.assertEqual(Pago.objects.get().fecha, ayer)

    def test_eliminar_un_pago_recalcula_el_estado(self):
        pago = self.pagar(1_500_000).data
        self.assertEqual(self.delete(f'/api/pagos/{pago["id"]}/').status_code, 204)
        self.assertEqual(self.inscripcion_api()['estado_pago'], Estado.PENDIENTE)

    def test_los_pagos_no_se_editan(self):
        pago = self.pagar(1000).data
        self.assertEqual(self.patch(f'/api/pagos/{pago["id"]}/', {'valor': 2000}).status_code, 405)

    def test_lista_los_pagos_de_una_inscripcion(self):
        self.pagar(1000)
        self.pagar(2000)
        pagos = self.get(f'/api/pagos/?inscripcion={self.inscripcion.id}').data['results']
        self.assertEqual(sorted(p['valor'] for p in pagos), [1000, 2000])

    def test_filtra_inscripciones_por_estado_de_pago(self):
        self.pagar(1000)
        self.assertEqual(len(self.get('/api/enrollments/?estado_pago=ACUERDO').data['results']), 1)
        self.assertEqual(len(self.get('/api/enrollments/?estado_pago=PENDIENTE').data['results']), 0)


class ValorDeInscripcionTests(PagosBase):
    def test_se_puede_inscribir_con_otro_valor(self):
        respuesta = self.post('/api/enrollments/', {
            'course': self.edicion.id, 'new_student_name': 'Laura', 'new_student_email': 'laura@example.com',
            'valor': 1_200_000,
        })
        self.assertEqual(respuesta.data['valor'], 1_200_000)

    def test_bajar_el_valor_al_monto_pagado_completa_el_pago(self):
        self.pagar(1_200_000)
        respuesta = self.patch(f'/api/enrollments/{self.inscripcion.id}/', {'valor': 1_200_000})
        self.assertEqual(respuesta.status_code, 200, respuesta.content)
        self.assertEqual(respuesta.data['estado_pago'], Estado.COMPLETO)

    def test_el_valor_no_baja_de_lo_pagado(self):
        self.pagar(1_200_000)
        respuesta = self.patch(f'/api/enrollments/{self.inscripcion.id}/', {'valor': 1_000_000})
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('valor', respuesta.data)

    def test_registro_no_cambia_el_valor(self):
        self.como('registro@example.com', Rol.REGISTRO)
        respuesta = self.patch(f'/api/enrollments/{self.inscripcion.id}/', {'valor': 1})
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('valor', respuesta.data)

    def test_el_valor_de_la_edicion_no_cambia_inscripciones_existentes(self):
        respuesta = self.patch(f'/api/courses/{self.edicion.id}/', {'valor': 2_000_000})
        self.assertEqual(respuesta.data['valor'], 2_000_000)
        self.assertEqual(self.inscripcion_api()['valor'], 1_500_000)


class PermisosYCentroTests(PagosBase):
    def test_registro_registra_pagos_pero_no_los_elimina(self):
        pago = self.pagar(1000).data
        registro = self.como('registro@example.com', Rol.REGISTRO)
        respuesta = self.pagar(2000)
        self.assertEqual(respuesta.status_code, 201)
        self.assertEqual(respuesta.data['registrado_por'], registro.email)
        self.assertEqual(self.delete(f'/api/pagos/{pago["id"]}/').status_code, 403)

    def test_staff_consulta_pero_no_registra(self):
        self.como('staff@example.com', Rol.STAFF)
        self.assertEqual(self.get('/api/pagos/').status_code, 200)
        self.assertEqual(self.pagar(1000).status_code, 403)

    def test_no_paga_inscripciones_de_otro_centro(self):
        ajena = Enrollment.objects.create(
            tenant=self.otro_centro, student=crear_usuario('ajeno@example.com'),
            course=crear_edicion(self.otro_centro), valor=100,
        )
        respuesta = self.post('/api/pagos/', {'inscripcion': ajena.id, 'valor': 100, 'medio': 'EFECTIVO'})
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('inscripcion', respuesta.data)

    def test_no_ve_pagos_de_otro_centro(self):
        ajena = Enrollment.objects.create(
            tenant=self.otro_centro, student=crear_usuario('ajeno@example.com'),
            course=crear_edicion(self.otro_centro), valor=100,
        )
        Pago.objects.create(tenant=self.otro_centro, inscripcion=ajena, valor=100, medio='EFECTIVO')
        self.assertEqual(self.get('/api/pagos/').data['count'], 0)

    def test_no_se_borra_una_inscripcion_o_edicion_con_pagos(self):
        self.pagar(1000)
        respuesta = self.delete(f'/api/enrollments/{self.inscripcion.id}/')
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('pagos', str(respuesta.data))
        self.assertEqual(self.delete(f'/api/courses/{self.edicion.id}/').status_code, 400)
        self.assertTrue(Enrollment.objects.filter(pk=self.inscripcion.pk).exists())
