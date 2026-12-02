from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from centers.asistencia import TipoAlerta, alertas_de_desercion
from centers.camino import Etapa, Motivo, camino_de
from centers.models import Asistencia, Course, DiaEdicion, Enrollment, Persona, Program
from tenants.models import Membresia
from tenants.tests import crear_centro, crear_usuario

Rol = Membresia.Rol
Estado = Enrollment.EstadoPago
Nivel = Program.Nivel


class DesercionBase(TestCase):
    """Edición de tres días que empezó hace `inicio` días (por defecto, el día 3 es hoy)."""

    inicio = 2

    def setUp(self):
        self.client = APIClient()
        self.hoy = timezone.localdate()
        self.admin = crear_usuario('admin@example.com')
        self.centro = crear_centro('centro-a', self.admin)
        Membresia.objects.create(tenant=self.centro, user=self.admin, role=Rol.ADMIN_CENTRO)
        self.client.force_authenticate(self.admin)
        self.programas = {
            nivel: Program.objects.create(
                tenant=self.centro, name=nivel.label, nivel=nivel, description='-',
                program_type='workshop', duration_hours=24, difficulty_level=1,
            )
            for nivel in Nivel
        }
        self.basico = self.edicion('Básico 5', self.inicio)

    def edicion(self, nombre, empezo_hace, nivel=Nivel.BASICO, dias=3, centro=None):
        centro = centro or self.centro
        primer_dia = self.hoy - timedelta(days=empezo_hace)
        ahora = timezone.now()
        edicion = Course.objects.create(
            tenant=centro, program=self.programas[nivel], name=nombre, max_students=20,
            start_date=ahora - timedelta(days=empezo_hace),
            end_date=ahora - timedelta(days=empezo_hace - dias + 1),
        )
        for numero in range(dias):
            DiaEdicion.objects.create(
                tenant=centro, course=edicion, numero=numero + 1, fecha=primer_dia + timedelta(days=numero),
            )
        return edicion

    def inscrito(self, email, edicion=None, estado_pago=Estado.COMPLETO, **extra):
        user = crear_usuario(email)
        persona = Persona.objects.create(
            tenant=self.centro, user=user, celular='300', angel_nombre='Marta', angel_celular='310',
        )
        inscripcion = Enrollment.objects.create(
            tenant=self.centro, student=user, course=edicion or self.basico, estado_pago=estado_pago, **extra,
        )
        return persona, inscripcion

    def llego(self, inscripcion, *numeros):
        for dia in inscripcion.course.dias.filter(numero__in=numeros):
            Asistencia.objects.create(
                tenant=self.centro, dia=dia, inscripcion=inscripcion, llego_oficina=timezone.now(),
            )

    def alertas(self, **params):
        return {a['nombre']: a for a in alertas_de_desercion(self.centro, hoy=self.hoy, **params)}


class TiposDeAlertaTests(DesercionBase):
    def setUp(self):
        super().setUp()
        _, self.completa = self.inscrito('completa@example.com')
        _, self.no_volvio = self.inscrito('novolvio@example.com')
        _, self.nunca = self.inscrito('nunca@example.com')
        _, self.intermitente = self.inscrito('intermitente@example.com')
        self.llego(self.completa, 1, 2)
        self.llego(self.no_volvio, 1)
        self.llego(self.intermitente, 2)

    def tipos(self):
        return {a['inscripcion']: a['tipo'] for a in alertas_de_desercion(self.centro, hoy=self.hoy)}

    def test_clasifica_a_quien_falto_un_dia_cerrado(self):
        self.assertEqual(self.tipos(), {
            self.no_volvio.id: TipoAlerta.NO_VOLVIO,
            self.nunca.id: TipoAlerta.NUNCA_LLEGO,
            self.intermitente.id: TipoAlerta.INTERMITENTE,
        })

    def test_primero_quien_no_volvio(self):
        primera = alertas_de_desercion(self.centro, hoy=self.hoy)[0]
        self.assertEqual(primera['tipo'], TipoAlerta.NO_VOLVIO)
        self.assertEqual(primera['dias_asistidos'], 1)
        self.assertEqual([d['numero'] for d in primera['faltados']], [2])
        self.assertEqual(primera['ultimo_asistido']['numero'], 1)
        self.assertEqual((primera['angel_nombre'], primera['angel_celular']), ('Marta', '310'))

    def test_el_dia_de_hoy_aun_no_cuenta_como_falta(self):
        self.assertNotIn(self.completa.id, self.tipos())

    def test_quien_no_continuo_o_no_pago_no_genera_alerta(self):
        Enrollment.objects.filter(pk=self.no_volvio.pk).update(status='dropped')
        Enrollment.objects.filter(pk=self.nunca.pk).update(estado_pago=Estado.PENDIENTE)
        self.assertEqual(set(self.tipos()), {self.intermitente.id})

    def test_ignora_ediciones_viejas_salvo_que_se_pidan(self):
        vieja = self.edicion('Básico 1', 90)
        _, inscripcion = self.inscrito('vieja@example.com', vieja)
        self.assertNotIn(inscripcion.id, self.tipos())
        alertas = alertas_de_desercion(self.centro, course_id=vieja.id, hoy=self.hoy)
        self.assertEqual([a['inscripcion'] for a in alertas], [inscripcion.id])


class CaminoConFaltasTests(DesercionBase):
    inicio = 30

    def camino(self, persona):
        return camino_de(Persona.objects.get(pk=persona.pk))

    def test_termino_con_faltas_queda_como_no_continuo_del_mismo_nivel(self):
        persona, inscripcion = self.inscrito('ana@example.com')
        self.llego(inscripcion, 1)
        camino = self.camino(persona)
        self.assertEqual((camino.etapa, camino.motivo), (Etapa.PROSPECTO, Motivo.NO_CONTINUO))
        self.assertEqual(camino.siguiente_nivel, Nivel.BASICO)

    def test_termino_completo_se_invita_al_siguiente(self):
        persona, inscripcion = self.inscrito('ana@example.com')
        self.llego(inscripcion, 1, 2, 3)
        camino = self.camino(persona)
        self.assertEqual((camino.motivo, camino.siguiente_nivel), (Motivo.NO_SIGUIENTE, Nivel.AVANZADO))

    def test_edicion_sin_dias_registrados_se_da_por_completa(self):
        Course.objects.filter(pk=self.basico.pk).first().dias.all().delete()
        persona, _ = self.inscrito('ana@example.com')
        self.assertEqual(self.camino(persona).motivo, Motivo.NO_SIGUIENTE)

    def test_pl_con_faltas_no_es_egresado(self):
        pl = self.edicion('PL 5', 20, Nivel.PL)
        persona, inscripcion = self.inscrito('ana@example.com', pl)
        self.llego(inscripcion, 1, 2)
        camino = self.camino(persona)
        self.assertEqual((camino.etapa, camino.siguiente_nivel), (Etapa.PROSPECTO, Nivel.PL))

    def test_mientras_la_edicion_corre_sigue_siendo_estudiante(self):
        en_curso = self.edicion('Básico 6', 1)
        persona, _ = self.inscrito('ana@example.com', en_curso)
        self.assertEqual(self.camino(persona).etapa, Etapa.ESTUDIANTE)


class AlertasApiTests(DesercionBase):
    def setUp(self):
        super().setUp()
        _, self.ana = self.inscrito('ana@example.com')
        self.llego(self.ana, 1)

    def get(self, url, centro='centro-a'):
        return self.client.get(url, HTTP_X_CENTRO=centro)

    def test_lista_las_alertas_del_centro(self):
        respuesta = self.get('/api/alertas-desercion/')
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['count'], 1)
        self.assertEqual(respuesta.data['results'][0]['tipo'], TipoAlerta.NO_VOLVIO)

    def test_filtra_por_tipo_y_edicion(self):
        self.assertEqual(self.get('/api/alertas-desercion/?tipo=NUNCA_LLEGO').data['count'], 0)
        otra = self.edicion('Básico 6', 2)
        self.assertEqual(self.get(f'/api/alertas-desercion/?course={otra.id}').data['count'], 0)

    def test_staff_las_consulta(self):
        staff = crear_usuario('staff@example.com')
        Membresia.objects.create(tenant=self.centro, user=staff, role=Rol.STAFF)
        self.client.force_authenticate(staff)
        self.assertEqual(self.get('/api/alertas-desercion/').data['count'], 1)

    def test_no_mezcla_centros(self):
        otro_admin = crear_usuario('otro@example.com')
        otro = crear_centro('centro-b', otro_admin)
        Membresia.objects.create(tenant=otro, user=otro_admin, role=Rol.ADMIN_CENTRO)
        self.client.force_authenticate(otro_admin)
        self.assertEqual(self.get('/api/alertas-desercion/', 'centro-b').data['count'], 0)
        self.assertEqual(self.get(f'/api/alertas-desercion/?course={self.basico.id}', 'centro-b').data['count'], 0)

    def test_exige_el_centro(self):
        superadmin = crear_usuario('root@example.com', is_superuser=True, is_staff=True)
        self.client.force_authenticate(superadmin)
        self.assertEqual(self.client.get('/api/alertas-desercion/').status_code, 400)
