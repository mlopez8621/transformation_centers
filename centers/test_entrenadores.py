from django.db import IntegrityError, transaction
from django.test import TestCase
from rest_framework.test import APIClient

from centers.models import Entrenador, EntrenadorEdicion
from tenants.models import Membresia
from tenants.tests import crear_centro, crear_edicion, crear_usuario

Rol = Membresia.Rol


class DirectorioBase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = crear_usuario('admin@example.com')
        self.centro = crear_centro('centro-a', self.admin)
        self.otro_centro = crear_centro('centro-b', crear_usuario('otro@example.com'))
        Membresia.objects.create(tenant=self.centro, user=self.admin, role=Rol.ADMIN_CENTRO)
        self.edicion = crear_edicion(self.centro)
        self.ana = Entrenador.objects.create(tenant=self.centro, nombre='Ana Coach', telefono='3001112233')
        self.luis = Entrenador.objects.create(tenant=self.centro, nombre='Luis Coach', telefono='3004445566')
        self.ajeno = Entrenador.objects.create(tenant=self.otro_centro, nombre='Ajeno', telefono='3000000000')
        self.como(self.admin)

    def como(self, user):
        self.client.force_authenticate(user)

    def con_rol(self, email, rol):
        user = crear_usuario(email)
        Membresia.objects.create(tenant=self.centro, user=user, role=rol)
        return user

    def get(self, url):
        return self.client.get(url, HTTP_X_CENTRO='centro-a')

    def post(self, url, datos=None):
        return self.client.post(url, datos or {}, format='json', HTTP_X_CENTRO='centro-a')

    def delete(self, url):
        return self.client.delete(url, HTTP_X_CENTRO='centro-a')

    def asignar(self, entrenador):
        return self.post(f'/api/courses/{self.edicion.id}/entrenador/', {'entrenador': entrenador.id})

    def entrenador_actual(self):
        return self.get(f'/api/courses/{self.edicion.id}/').data['entrenador']


class DirectorioTests(DirectorioBase):
    def test_crea_entrenadores_en_su_centro(self):
        respuesta = self.post('/api/entrenadores/', {'nombre': 'Marta', 'telefono': '3109998877'})
        self.assertEqual(respuesta.status_code, 201, respuesta.content)
        self.assertEqual(Entrenador.objects.get(pk=respuesta.data['id']).tenant, self.centro)

    def test_exige_nombre_y_telefono(self):
        respuesta = self.post('/api/entrenadores/', {})
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('nombre', respuesta.data)
        self.assertIn('telefono', respuesta.data)

    def test_solo_lista_los_del_centro(self):
        nombres = {e['nombre'] for e in self.get('/api/entrenadores/').data['results']}
        self.assertEqual(nombres, {'Ana Coach', 'Luis Coach'})

    def test_filtra_los_activos(self):
        Entrenador.objects.filter(pk=self.luis.pk).update(activo=False)
        nombres = {e['nombre'] for e in self.get('/api/entrenadores/?activos=1').data['results']}
        self.assertEqual(nombres, {'Ana Coach'})

    def test_staff_y_registro_consultan_pero_no_modifican(self):
        for email, rol in [('staff@example.com', Rol.STAFF), ('registro@example.com', Rol.REGISTRO)]:
            with self.subTest(rol=rol):
                self.como(self.con_rol(email, rol))
                self.assertEqual(self.get('/api/entrenadores/').status_code, 200)
                self.assertEqual(self.post('/api/entrenadores/', {'nombre': 'X', 'telefono': '1'}).status_code, 403)

    def test_elimina_un_entrenador_que_nunca_dirigio(self):
        self.assertEqual(self.delete(f'/api/entrenadores/{self.luis.id}/').status_code, 204)

    def test_no_elimina_a_quien_ya_dirigio_para_no_perder_el_historial(self):
        self.asignar(self.ana)
        respuesta = self.delete(f'/api/entrenadores/{self.ana.id}/')
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('Desactívalo', str(respuesta.data))
        self.assertTrue(Entrenador.objects.filter(pk=self.ana.pk).exists())


class EntrenadorDeEdicionTests(DirectorioBase):
    def test_la_edicion_empieza_sin_entrenador(self):
        self.assertIsNone(self.entrenador_actual())

    def test_asigna_entrenador(self):
        respuesta = self.asignar(self.ana)
        self.assertEqual(respuesta.status_code, 200, respuesta.content)
        entrenador = self.entrenador_actual()
        self.assertEqual(entrenador['entrenador_nombre'], 'Ana Coach')
        self.assertEqual(entrenador['entrenador_telefono'], '3001112233')
        self.assertEqual(entrenador['asignado_por'], self.admin.email)

    def test_cambiar_entrenador_conserva_el_historial(self):
        self.asignar(self.ana)
        self.asignar(self.luis)

        self.assertEqual(self.entrenador_actual()['entrenador_nombre'], 'Luis Coach')
        historial = self.get(f'/api/courses/{self.edicion.id}/entrenadores/').data
        self.assertEqual([p['entrenador_nombre'] for p in historial], ['Luis Coach', 'Ana Coach'])
        self.assertIsNone(historial[0]['hasta'])
        self.assertIsNotNone(historial[1]['hasta'])
        self.assertEqual(historial[1]['hasta'], historial[0]['desde'])

    def test_reasignar_al_mismo_no_crea_otro_periodo(self):
        self.asignar(self.ana)
        self.asignar(self.ana)
        self.assertEqual(EntrenadorEdicion.objects.count(), 1)

    def test_quitar_entrenador_deja_la_edicion_sin_entrenador_y_conserva_el_historial(self):
        self.asignar(self.ana)
        self.assertEqual(self.delete(f'/api/courses/{self.edicion.id}/entrenador/').status_code, 204)
        self.assertIsNone(self.entrenador_actual())
        self.assertEqual(len(self.get(f'/api/courses/{self.edicion.id}/entrenadores/').data), 1)

    def test_no_asigna_entrenadores_de_otro_centro(self):
        respuesta = self.asignar(self.ajeno)
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('entrenador', respuesta.data)

    def test_no_asigna_entrenadores_inactivos(self):
        Entrenador.objects.filter(pk=self.luis.pk).update(activo=False)
        self.assertEqual(self.asignar(self.luis).status_code, 400)

    def test_no_toca_ediciones_de_otro_centro(self):
        edicion_ajena = crear_edicion(self.otro_centro)
        respuesta = self.post(f'/api/courses/{edicion_ajena.id}/entrenador/', {'entrenador': self.ana.id})
        self.assertEqual(respuesta.status_code, 404)

    def test_registro_no_cambia_entrenadores(self):
        self.como(self.con_rol('registro@example.com', Rol.REGISTRO))
        self.assertEqual(self.asignar(self.ana).status_code, 403)
        self.assertEqual(self.get(f'/api/courses/{self.edicion.id}/entrenadores/').status_code, 200)

    def test_la_base_impide_dos_entrenadores_vigentes(self):
        EntrenadorEdicion.objects.create(tenant=self.centro, course=self.edicion, entrenador=self.ana)
        with self.assertRaises(IntegrityError), transaction.atomic():
            EntrenadorEdicion.objects.create(tenant=self.centro, course=self.edicion, entrenador=self.luis)
