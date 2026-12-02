from django.contrib.auth import get_user_model

from centers.models import Enrollment, Program
from centers.test_grupos import GruposBase
from tenants.models import Membresia
from tenants.tests import crear_centro, crear_usuario
from users.models import TokenSesion

Rol = Membresia.Rol
User = get_user_model()


class EquipoBase(GruposBase):
    url = '/api/miembros/'

    def crear(self, user=None, **datos):
        datos = {'first_name': 'Sofía', 'last_name': 'Ríos', 'email': 'sofia@example.com', 'celular': '3001112233', **datos}
        return self.post(self.url, datos, user=user)

    def patch(self, url, data, user=None, centro='centro-a'):
        return self.como(user or self.admin).patch(url, data, format='json', HTTP_X_CENTRO=centro)

    def roles_activos(self, user):
        return set(user.membresias.filter(tenant=self.centro, is_active=True).values_list('role', flat=True))


class CrearMiembroTests(EquipoBase):
    def test_el_administrador_crea_un_staff_con_clave_temporal(self):
        respuesta = self.crear(roles=['STAFF'])
        self.assertEqual(respuesta.status_code, 201, respuesta.data)
        self.assertEqual(respuesta.data['roles'], ['STAFF'])
        self.assertTrue(respuesta.data['puede_cambiar_clave'])
        sofia = User.objects.get(email='sofia@example.com')
        self.assertTrue(sofia.check_password(respuesta.data['clave']))
        self.assertEqual((sofia.first_name, sofia.phone), ('Sofía', '3001112233'))
        self.assertEqual(self.roles_activos(sofia), {Rol.STAFF})

    def test_una_persona_puede_ser_staff_y_senior(self):
        respuesta = self.crear(roles=['SENIOR', 'STAFF'])
        self.assertEqual(respuesta.status_code, 201, respuesta.data)
        self.assertEqual(respuesta.data['roles'], ['STAFF', 'SENIOR'])

    def test_crea_usuarios_de_oficina(self):
        respuesta = self.crear(roles=['REGISTRO'])
        self.assertEqual(respuesta.status_code, 201, respuesta.data)
        self.assertEqual(self.roles_activos(User.objects.get(email='sofia@example.com')), {Rol.REGISTRO})

    def test_exige_al_menos_un_rol_y_no_acepta_administrador_ni_estudiante(self):
        self.assertEqual(self.crear(roles=[]).status_code, 400)
        self.assertEqual(self.crear(roles=['ADMIN_CENTRO']).status_code, 400)
        self.assertEqual(self.crear(roles=['ESTUDIANTE']).status_code, 400)
        self.assertFalse(User.objects.filter(email='sofia@example.com').exists())

    def test_a_un_estudiante_del_centro_le_suma_el_rol_sin_cambiarle_la_clave(self):
        persona, _ = self.inscrito('ex@example.com')
        Membresia.objects.create(tenant=self.centro, user=persona.user, role=Rol.ESTUDIANTE)
        respuesta = self.crear(email='EX@example.com', roles=['STAFF'])
        self.assertEqual(respuesta.status_code, 201, respuesta.data)
        self.assertIsNone(respuesta.data['clave'])
        persona.user.refresh_from_db()
        self.assertTrue(persona.user.check_password('clave-segura-123'))
        self.assertEqual(self.roles_activos(persona.user), {Rol.ESTUDIANTE, Rol.STAFF})

    def test_si_la_cuenta_nunca_tuvo_clave_se_la_genera(self):
        persona, _ = self.inscrito('sinclave@example.com')
        persona.user.set_unusable_password()
        persona.user.save()
        respuesta = self.crear(email='sinclave@example.com', roles=['SENIOR'])
        self.assertEqual(respuesta.status_code, 201, respuesta.data)
        persona.user.refresh_from_db()
        self.assertTrue(persona.user.check_password(respuesta.data['clave']))

    def test_no_repite_a_quien_ya_esta_en_el_equipo(self):
        self.assertEqual(self.crear(email='laura@example.com', roles=['SENIOR']).status_code, 400)

    def test_no_toca_al_superadmin(self):
        crear_usuario('root@example.com', is_superuser=True, is_staff=True)
        self.assertEqual(self.crear(email='root@example.com', roles=['STAFF']).status_code, 400)
        self.assertFalse(Membresia.objects.filter(user__email='root@example.com').exists())

    def test_solo_el_administrador_gestiona_el_equipo(self):
        for user in (self.registro, self.laura):
            self.assertEqual(self.get(self.url, user=user).status_code, 403)
            self.assertEqual(self.crear(user=user, roles=['STAFF']).status_code, 403)

    def test_otro_centro_no_ve_ni_crea_en_este(self):
        otro_admin = crear_usuario('otro@example.com')
        otro = crear_centro('centro-b', otro_admin)
        Membresia.objects.create(tenant=otro, user=otro_admin, role=Rol.ADMIN_CENTRO)
        self.assertEqual(self.get(self.url, user=otro_admin).status_code, 404)
        self.assertEqual(self.crear(user=otro_admin, roles=['STAFF']).status_code, 404)


class ListarYEditarMiembrosTests(EquipoBase):
    def test_lista_al_equipo_y_al_administrador_sin_estudiantes(self):
        respuesta = self.get(self.url)
        self.assertEqual(respuesta.status_code, 200)
        por_correo = {m['email']: m for m in respuesta.data}
        self.assertEqual(set(por_correo), {'admin@example.com', 'laura@example.com', 'pedro@example.com', 'registro@example.com'})
        self.assertTrue(por_correo['admin@example.com']['es_admin'])
        self.assertFalse(por_correo['admin@example.com']['puede_cambiar_clave'])
        self.assertEqual(por_correo['laura@example.com']['roles'], ['STAFF'])

    def test_cambiar_roles_desactiva_sin_borrar(self):
        respuesta = self.patch(f'{self.url}{self.laura.id}/', {'roles': ['SENIOR']})
        self.assertEqual(respuesta.status_code, 200, respuesta.data)
        self.assertEqual(respuesta.data['roles'], ['SENIOR'])
        self.assertTrue(Membresia.objects.filter(user=self.laura, role=Rol.STAFF, is_active=False).exists())

        respuesta = self.patch(f'{self.url}{self.laura.id}/', {'roles': []})
        self.assertEqual(respuesta.data['roles'], [])
        self.assertEqual(self.roles_activos(self.laura), set())
        self.assertIn('laura@example.com', [m['email'] for m in self.get(self.url).data])

    def test_corrige_los_datos_pero_no_el_correo(self):
        respuesta = self.patch(f'{self.url}{self.laura.id}/', {'first_name': 'Laura', 'celular': '3009998877'})
        self.assertEqual(respuesta.status_code, 200, respuesta.data)
        self.laura.refresh_from_db()
        self.assertEqual((self.laura.first_name, self.laura.phone), ('Laura', '3009998877'))
        self.assertEqual(self.patch(f'{self.url}{self.laura.id}/', {'email': 'nuevo@example.com'}).status_code, 400)

    def test_no_cambia_datos_de_una_cuenta_que_se_usa_en_otro_centro(self):
        otro = crear_centro('centro-b', crear_usuario('otro@example.com'))
        Membresia.objects.create(tenant=otro, user=self.laura, role=Rol.STAFF)
        respuesta = self.patch(f'{self.url}{self.laura.id}/', {'first_name': 'Otra'})
        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(self.patch(f'{self.url}{self.laura.id}/', {'roles': ['STAFF', 'SENIOR']}).status_code, 200)


class NuevaClaveTests(EquipoBase):
    def test_genera_una_clave_nueva_y_cierra_sus_sesiones(self):
        TokenSesion.crear(self.laura)
        respuesta = self.post(f'{self.url}{self.laura.id}/clave/', {})
        self.assertEqual(respuesta.status_code, 200, respuesta.data)
        self.laura.refresh_from_db()
        self.assertTrue(self.laura.check_password(respuesta.data['clave']))
        self.assertFalse(self.laura.tokens_sesion.exists())

    def test_no_cambia_la_clave_de_quien_administra_o_esta_en_otro_centro(self):
        self.assertEqual(self.post(f'{self.url}{self.admin.id}/clave/', {}).status_code, 400)
        otro = crear_centro('centro-b', crear_usuario('otro@example.com'))
        Membresia.objects.create(tenant=otro, user=self.pedro, role=Rol.REGISTRO)
        self.assertEqual(self.post(f'{self.url}{self.pedro.id}/clave/', {}).status_code, 400)
        self.pedro.refresh_from_db()
        self.assertTrue(self.pedro.check_password('clave-segura-123'))


class StaffYSeniorPorNivelTests(EquipoBase):
    def setUp(self):
        super().setUp()
        self.marta = self.miembro('marta@example.com', Rol.SENIOR)
        self.pl = self.edicion('PL 5', 2, nivel=Program.Nivel.PL)
        _, self.fabio = self.inscrito('fabio@example.com', edicion=self.pl)

    def test_el_basico_lo_acompana_el_staff_y_el_pl_el_senior(self):
        basico = self.get(f'/api/courses/{self.basico.id}/grupos/').data
        pl = self.get(f'/api/courses/{self.pl.id}/grupos/').data
        self.assertEqual((basico['rol'], pl['rol']), ('STAFF', 'SENIOR'))
        self.assertEqual({g['staff'] for g in basico['grupos']}, {self.laura.id, self.pedro.id})
        self.assertEqual([g['staff'] for g in pl['grupos']], [self.marta.id])

    def test_no_se_asigna_un_staff_al_pl_ni_un_senior_al_basico(self):
        url = f'/api/courses/{self.pl.id}/asignar-staff/'
        self.assertEqual(self.post(url, {'inscripciones': [self.fabio.id], 'staff': self.laura.id}).status_code, 400)
        self.assertEqual(self.post(url, {'inscripciones': [self.fabio.id], 'staff': self.marta.id}).status_code, 200)
        url = f'/api/courses/{self.basico.id}/asignar-staff/'
        ana = self.inscripciones['ana']
        self.assertEqual(self.post(url, {'inscripciones': [ana.id], 'staff': self.marta.id}).status_code, 400)

    def test_quien_es_staff_y_senior_acompana_ambos_niveles(self):
        Membresia.objects.create(tenant=self.centro, user=self.laura, role=Rol.SENIOR)
        url = f'/api/courses/{self.pl.id}/asignar-staff/'
        self.assertEqual(self.post(url, {'inscripciones': [self.fabio.id], 'staff': self.laura.id}).status_code, 200)

    def test_el_senior_ve_su_grupo_y_escribe_notas(self):
        Enrollment.objects.filter(pk=self.fabio.pk).update(staff=self.marta)
        grupo = self.get('/api/mi-grupo/', user=self.marta)
        self.assertEqual(grupo.status_code, 200)
        self.assertEqual([e['inscripcion'] for e in grupo.data['results']], [self.fabio.id])
        nota = self.post('/api/notas/', {'inscripcion': self.fabio.id, 'tipo': 'OBSERVACION', 'texto': 'Muy comprometido'}, user=self.marta)
        self.assertEqual(nota.status_code, 201, nota.data)

    def test_repartir_en_el_pl_solo_usa_seniors(self):
        url = f'/api/courses/{self.pl.id}/repartir-staff/'
        self.assertEqual(self.post(url, {'staff': [self.laura.id]}).status_code, 400)
        respuesta = self.post(url, {'staff': [self.marta.id]})
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.data['sin_asignar'], [])
