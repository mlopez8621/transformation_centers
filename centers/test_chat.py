from centers.models import Conversacion, Enrollment, Mensaje
from centers.test_estudiante import EstudianteBase
from tenants.models import Membresia

URL = '/api/conversaciones/'
Tipo = Conversacion.Tipo


class ChatBase(EstudianteBase):
    def conversaciones(self, user, **params):
        query = '&'.join(f'{k}={v}' for k, v in params.items())
        respuesta = self.get(f'{URL}?{query}', user)
        self.assertEqual(respuesta.status_code, 200, respuesta.data)
        return {c['titulo']: c for c in respuesta.data}

    def grupo_de_laura(self):
        return Conversacion.objects.get(tipo=Tipo.GRUPO, staff=self.laura, course=self.basico)

    def directa(self, nombre):
        self.conversaciones(self.laura)
        return Conversacion.objects.get(tipo=Tipo.DIRECTA, staff=self.laura, inscripcion=self.inscripciones[nombre])

    def enviar(self, conversacion, user, texto='Hola'):
        return self.post(f'{URL}{conversacion.id}/mensajes/', {'texto': texto}, user)


class ConversacionesTests(ChatBase):
    def test_el_staff_tiene_una_directa_por_estudiante_y_una_de_grupo(self):
        titulos = self.conversaciones(self.laura)
        self.assertEqual(set(titulos), {'Ana', 'Beto', 'Mi grupo · Básico 5'})

    def test_el_estudiante_ve_su_directa_y_su_grupo(self):
        titulos = self.conversaciones(self.ana_user)
        nombre_laura = self.laura.get_full_name()
        self.assertEqual(set(titulos), {nombre_laura, f'Grupo de {nombre_laura} · Básico 5'})

    def test_no_se_crean_dos_veces(self):
        self.conversaciones(self.laura)
        self.conversaciones(self.ana_user)
        self.assertEqual(Conversacion.objects.filter(staff=self.laura).count(), 3)

    def test_registro_no_tiene_mensajes(self):
        self.assertEqual(self.get(URL, self.registro).status_code, 403)

    def test_el_administrador_revisa_todas(self):
        self.conversaciones(self.laura)
        self.conversaciones(self.pedro)
        self.assertEqual(len(self.get(f'{URL}?todas=1').data), 5)
        self.assertEqual(len(self.get(URL).data), 0)


class MensajesTests(ChatBase):
    def test_conversacion_directa(self):
        directa = self.directa('ana')
        self.assertEqual(self.enviar(directa, self.laura, '¿Cómo vas?').status_code, 201)
        self.assertEqual(self.enviar(directa, self.ana_user, 'Bien').status_code, 201)
        mensajes = self.get(f'{URL}{directa.id}/mensajes/', self.ana_user).data
        self.assertEqual([(m['texto'], m['propio']) for m in mensajes], [('¿Cómo vas?', False), ('Bien', True)])

    def test_otro_estudiante_no_entra_a_la_directa(self):
        directa = self.directa('ana')
        beto = self.inscripciones['beto'].student
        self.assertEqual(self.enviar(directa, beto).status_code, 403)
        self.assertEqual(self.get(f'{URL}{directa.id}/mensajes/', beto).status_code, 403)

    def test_el_grupo_es_de_los_estudiantes_del_staff(self):
        self.conversaciones(self.laura)
        grupo = self.grupo_de_laura()
        carla = self.inscripciones['carla'].student
        Membresia.objects.create(tenant=self.centro, user=carla, role=Membresia.Rol.ESTUDIANTE)
        self.assertEqual(self.enviar(grupo, self.inscripciones['beto'].student).status_code, 201)
        self.assertEqual(self.enviar(grupo, carla).status_code, 403)
        self.assertEqual(self.enviar(grupo, self.pedro).status_code, 403)

    def test_quien_sale_del_grupo_deja_de_escribir(self):
        self.conversaciones(self.laura)
        grupo = self.grupo_de_laura()
        Enrollment.objects.filter(pk=self.ana.pk).update(staff=self.pedro)
        self.assertEqual(self.enviar(grupo, self.ana_user).status_code, 403)

    def test_el_administrador_lee_pero_no_escribe(self):
        directa = self.directa('ana')
        self.enviar(directa, self.laura)
        self.assertEqual(len(self.get(f'{URL}{directa.id}/mensajes/').data), 1)
        self.assertEqual(self.enviar(directa, self.admin).status_code, 403)

    def test_rechaza_mensaje_vacio(self):
        self.assertEqual(self.enviar(self.directa('ana'), self.laura, '   ').status_code, 400)

    def test_solo_los_nuevos_con_despues(self):
        directa = self.directa('ana')
        primero = self.enviar(directa, self.laura, 'uno').data['id']
        self.enviar(directa, self.laura, 'dos')
        nuevos = self.get(f'{URL}{directa.id}/mensajes/?despues={primero}', self.ana_user).data
        self.assertEqual([m['texto'] for m in nuevos], ['dos'])

    def test_cuenta_los_no_leidos(self):
        directa = self.directa('ana')
        self.enviar(directa, self.laura, 'uno')
        self.enviar(directa, self.laura, 'dos')
        conversacion = self.conversaciones(self.ana_user)[self.laura.get_full_name()]
        self.assertEqual(conversacion['sin_leer'], 2)
        self.assertEqual(conversacion['ultimo_mensaje']['texto'], 'dos')
        self.get(f'{URL}{directa.id}/mensajes/', self.ana_user)
        self.assertEqual(self.conversaciones(self.ana_user)[self.laura.get_full_name()]['sin_leer'], 0)
        self.assertEqual(self.conversaciones(self.laura)['Ana']['sin_leer'], 0)

    def test_no_ve_conversaciones_de_otro_centro(self):
        directa = self.directa('ana')
        self.assertEqual(Mensaje.objects.count(), 0)
        respuesta = self.como(self.laura).get(f'{URL}{directa.id}/mensajes/', HTTP_X_CENTRO='otro')
        self.assertIn(respuesta.status_code, (403, 404))
