from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from centers.camino import Etapa, Motivo, camino_de
from centers.models import Course, Enrollment, LlamadaInvitacion, Persona, Program
from tenants.models import Membresia
from tenants.tests import crear_centro, crear_usuario

Rol = Membresia.Rol
Nivel = Program.Nivel
Estado = Enrollment.EstadoPago


class CaminoBase(TestCase):
    def setUp(self):
        self.ahora = timezone.now()
        self.admin = crear_usuario('admin@example.com')
        self.centro = crear_centro('centro-a', self.admin)
        Membresia.objects.create(tenant=self.centro, user=self.admin, role=Rol.ADMIN_CENTRO)
        self.programas = {
            nivel: Program.objects.create(
                tenant=self.centro, name=nivel.label, nivel=nivel, description='-',
                program_type='workshop', duration_hours=24, difficulty_level=1,
            )
            for nivel in Nivel
        }

    def edicion(self, nivel, dias_desde_hoy, nombre=None, centro=None):
        """Edición de tres días que empieza `dias_desde_hoy` días a partir de hoy (negativo: en el pasado)."""
        inicio = self.ahora + timedelta(days=dias_desde_hoy)
        return Course.objects.create(
            tenant=centro or self.centro, program=self.programas[nivel], name=nombre or f'{nivel.label} {dias_desde_hoy}',
            start_date=inicio, end_date=inicio + timedelta(days=3), max_students=20,
        )

    def persona(self, email='julian@example.com', celular='3001234567'):
        return Persona.objects.create(tenant=self.centro, user=crear_usuario(email), celular=celular)

    def inscribir(self, persona, edicion, estado_pago=Estado.COMPLETO, status='approved'):
        return Enrollment.objects.create(
            tenant=self.centro, student=persona.user, course=edicion, estado_pago=estado_pago, status=status,
        )

    def camino(self, persona):
        return camino_de(Persona.objects.get(pk=persona.pk), self.ahora)


class CaminoTests(CaminoBase):
    def test_quien_cursa_y_pago_es_estudiante(self):
        persona = self.persona()
        self.inscribir(persona, self.edicion(Nivel.BASICO, -1), Estado.ACUERDO)
        self.assertEqual(self.camino(persona).etapa, Etapa.ESTUDIANTE)

    def test_inscrito_y_pago_en_una_edicion_futura_es_estudiante(self):
        persona = self.persona()
        self.inscribir(persona, self.edicion(Nivel.BASICO, -60))
        self.inscribir(persona, self.edicion(Nivel.AVANZADO, 10))
        self.assertEqual(self.camino(persona).etapa, Etapa.ESTUDIANTE)

    def test_termino_basico_y_no_se_inscribio_en_avanzado(self):
        persona = self.persona()
        basico = self.inscribir(persona, self.edicion(Nivel.BASICO, -30))
        camino = self.camino(persona)
        self.assertEqual(camino.etapa, Etapa.PROSPECTO)
        self.assertEqual(camino.motivo, Motivo.NO_SIGUIENTE)
        self.assertEqual(camino.ultima, basico)
        self.assertEqual(camino.siguiente_nivel, Nivel.AVANZADO)

    def test_no_continuo_el_basico(self):
        persona = self.persona()
        self.inscribir(persona, self.edicion(Nivel.BASICO, -1), status='dropped')
        camino = self.camino(persona)
        self.assertEqual((camino.etapa, camino.motivo), (Etapa.PROSPECTO, Motivo.NO_CONTINUO))
        self.assertEqual(camino.siguiente_nivel, Nivel.BASICO)

    def test_inscrito_en_el_siguiente_sin_pagar_sigue_siendo_prospecto(self):
        persona = self.persona()
        self.inscribir(persona, self.edicion(Nivel.BASICO, -30))
        avanzado = self.inscribir(persona, self.edicion(Nivel.AVANZADO, 10), Estado.PENDIENTE)
        camino = self.camino(persona)
        self.assertEqual((camino.etapa, camino.motivo), (Etapa.PROSPECTO, Motivo.NO_SIGUIENTE))
        self.assertEqual(camino.inscripcion_sin_pago, avanzado)

    def test_al_pagar_vuelve_a_ser_estudiante(self):
        persona = self.persona()
        self.inscribir(persona, self.edicion(Nivel.BASICO, -30))
        avanzado = self.inscribir(persona, self.edicion(Nivel.AVANZADO, 10), Estado.PENDIENTE)
        Enrollment.objects.filter(pk=avanzado.pk).update(estado_pago=Estado.ACUERDO)
        self.assertEqual(self.camino(persona).etapa, Etapa.ESTUDIANTE)

    def test_en_sala_sin_pago_es_prospecto_por_pago(self):
        persona = self.persona()
        self.inscribir(persona, self.edicion(Nivel.BASICO, -1), Estado.PENDIENTE)
        camino = self.camino(persona)
        self.assertEqual((camino.etapa, camino.motivo), (Etapa.PROSPECTO, Motivo.SIN_PAGO))
        self.assertEqual(camino.siguiente_nivel, Nivel.BASICO)

    def test_registrada_sin_inscripciones(self):
        camino = self.camino(self.persona())
        self.assertEqual((camino.etapa, camino.motivo), (Etapa.PROSPECTO, Motivo.SIN_INSCRIPCION))
        self.assertEqual(camino.siguiente_nivel, Nivel.BASICO)

    def test_termino_el_programa_de_liderazgo(self):
        persona = self.persona()
        self.inscribir(persona, self.edicion(Nivel.BASICO, -200))
        self.inscribir(persona, self.edicion(Nivel.AVANZADO, -120))
        self.inscribir(persona, self.edicion(Nivel.PL, -30))
        self.assertEqual(self.camino(persona).etapa, Etapa.EGRESADO)

    def test_no_continuo_el_pl_es_prospecto_de_pl(self):
        persona = self.persona()
        self.inscribir(persona, self.edicion(Nivel.PL, -30), status='dropped')
        camino = self.camino(persona)
        self.assertEqual((camino.etapa, camino.siguiente_nivel), (Etapa.PROSPECTO, Nivel.PL))

    def test_inscripciones_de_otro_centro_no_cuentan(self):
        otro = crear_centro('centro-b', crear_usuario('otro@example.com'))
        persona = self.persona()
        self.inscribir(persona, self.edicion(Nivel.BASICO, -30))
        Enrollment.objects.create(
            tenant=otro, student=persona.user, course=self.edicion(Nivel.AVANZADO, 10, centro=otro),
            estado_pago=Estado.COMPLETO,
        )
        self.assertEqual(self.camino(persona).etapa, Etapa.PROSPECTO)


class ProspectosApiTests(CaminoBase):
    def setUp(self):
        super().setUp()
        self.client = APIClient()
        self.client.force_authenticate(self.admin)
        self.estudiante = self.persona('estudiante@example.com')
        self.inscribir(self.estudiante, self.edicion(Nivel.BASICO, -1))
        self.ana = self.persona('ana@example.com', '3101111111')
        self.inscribir(self.ana, self.edicion(Nivel.BASICO, -30, 'Básico 4'))
        self.luis = self.persona('luis@example.com', '3102222222')
        self.inscribir(self.luis, self.edicion(Nivel.AVANZADO, -30, 'Avanzado 4'))

    def get(self, url):
        return self.client.get(url, HTTP_X_CENTRO='centro-a')

    def post(self, url, datos):
        return self.client.post(url, datos, format='json', HTTP_X_CENTRO='centro-a')

    def emails(self, respuesta):
        return [f['email'] for f in respuesta.data['results']]

    def llamar(self, persona, resultado='NO_CONTESTA', **extra):
        return self.post('/api/llamadas-invitacion/', {'persona': persona.id, 'resultado': resultado, **extra})

    def test_lista_solo_prospectos_con_su_ultimo_entrenamiento(self):
        respuesta = self.get('/api/prospectos/')
        self.assertEqual(respuesta.status_code, 200)
        self.assertCountEqual(self.emails(respuesta), ['ana@example.com', 'luis@example.com'])
        ana = next(f for f in respuesta.data['results'] if f['email'] == 'ana@example.com')
        self.assertEqual(ana['celular'], '3101111111')
        self.assertEqual(ana['ultima']['course_name'], 'Básico 4')
        self.assertEqual(ana['siguiente_nivel'], Nivel.AVANZADO)
        self.assertEqual(ana['motivo'], Motivo.NO_SIGUIENTE)

    def test_filtra_por_nivel_siguiente(self):
        self.assertEqual(self.emails(self.get('/api/prospectos/?nivel=PL')), ['luis@example.com'])

    def test_anota_llamada_y_ordena_primero_a_quien_no_se_ha_llamado(self):
        edicion = self.edicion(Nivel.AVANZADO, 20, 'Avanzado 5')
        respuesta = self.llamar(self.ana, 'INTERESADO', edicion_invitada=edicion.id, nota='Quiere ir')
        self.assertEqual(respuesta.status_code, 201, respuesta.content)
        self.assertEqual(respuesta.data['registrado_por'], self.admin.email)
        self.assertEqual(respuesta.data['edicion_invitada_nombre'], 'Avanzado 5')

        filas = self.get('/api/prospectos/').data['results']
        self.assertEqual([f['email'] for f in filas], ['luis@example.com', 'ana@example.com'])
        self.assertEqual(filas[1]['llamadas'], 1)
        self.assertEqual(filas[1]['ultima_llamada']['resultado'], 'INTERESADO')

    def test_filtra_quienes_no_se_han_llamado(self):
        self.llamar(self.ana)
        self.assertEqual(self.emails(self.get('/api/prospectos/?sin_llamar=1')), ['luis@example.com'])

    def test_historial_de_llamadas_de_una_persona(self):
        self.llamar(self.ana, 'NO_CONTESTA')
        self.llamar(self.ana, 'VOLVER_A_LLAMAR')
        self.llamar(self.luis)
        llamadas = self.get(f'/api/llamadas-invitacion/?persona={self.ana.id}').data['results']
        self.assertEqual(len(llamadas), 2)

    def test_rechaza_resultado_invalido_y_fecha_futura(self):
        self.assertIn('resultado', self.llamar(self.ana, 'TAL_VEZ').data)
        futura = (timezone.now() + timedelta(days=1)).isoformat()
        self.assertIn('fecha', self.llamar(self.ana, fecha=futura).data)

    def test_no_llama_personas_ni_invita_a_ediciones_de_otro_centro(self):
        otro = crear_centro('centro-b', crear_usuario('otro@example.com'))
        ajena = Persona.objects.create(tenant=otro, user=crear_usuario('ajena@example.com'))
        self.assertIn('persona', self.llamar(ajena).data)
        edicion_ajena = self.edicion(Nivel.AVANZADO, 20, centro=otro)
        self.assertIn('edicion_invitada', self.llamar(self.ana, edicion_invitada=edicion_ajena.id).data)

    def test_la_ficha_muestra_la_etapa(self):
        ficha = self.get(f'/api/personas/{self.ana.id}/').data
        self.assertEqual(ficha['camino']['etapa'], Etapa.PROSPECTO)
        self.assertEqual(self.get(f'/api/personas/{self.estudiante.id}/').data['camino']['etapa'], Etapa.ESTUDIANTE)

    def test_permisos(self):
        registro = crear_usuario('registro@example.com')
        Membresia.objects.create(tenant=self.centro, user=registro, role=Rol.REGISTRO)
        staff = crear_usuario('staff@example.com')
        Membresia.objects.create(tenant=self.centro, user=staff, role=Rol.STAFF)

        llamada_admin = self.llamar(self.ana).data
        self.client.force_authenticate(registro)
        propia = self.llamar(self.luis).data
        self.assertEqual(
            self.client.delete(f'/api/llamadas-invitacion/{llamada_admin["id"]}/', HTTP_X_CENTRO='centro-a').status_code,
            403,
        )
        self.assertEqual(
            self.client.delete(f'/api/llamadas-invitacion/{propia["id"]}/', HTTP_X_CENTRO='centro-a').status_code,
            204,
        )

        self.client.force_authenticate(staff)
        self.assertEqual(self.get('/api/prospectos/').status_code, 200)
        self.assertEqual(self.llamar(self.ana).status_code, 403)
        self.assertEqual(LlamadaInvitacion.objects.count(), 1)
