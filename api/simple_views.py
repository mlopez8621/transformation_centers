from datetime import date, datetime, time

from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.exceptions import MethodNotAllowed, NotFound, PermissionDenied, ValidationError
from rest_framework.response import Response
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Prefetch, Q, Sum
from django.db.models.functions import Coalesce
from django.http import JsonResponse
from django.utils import timezone
from tenants.models import Tenant
from centers.asistencia import alertas_de_desercion, planilla_del_dia
from centers.camino import Etapa, camino_de
from centers.chat import (
    asegurar_conversaciones, datos_mensaje, mensajes_de, participa, puede_leer, resumen as resumen_conversaciones,
)
from centers.equipo import la_gestiona_el_centro, miembros_del_equipo
from centers.estudiante import AccesoNoPermitido, clave_nueva, dar_acceso, inicio_del_estudiante
from centers.rueda import datos_rueda, es_la_persona, guardar_carta, puede_acompanar, registrar_evaluacion
from centers.grupos import datos_estudiante, dirige, ediciones_que_dirige, grupos_de_edicion, inscripciones_del_grupo, repartir
from centers.models import (
    AspectoRueda, Conversacion, Mensaje, Program, Course, DiaEdicion, Enrollment, Entrenador, EntrenadorEdicion, EquipoPL,
    Fundacion, Legado, LlamadaInvitacion, LlamadaSeguimiento, NotaObservador, Pago, Persona, PiezasAvanzado, RecaudoLegado,
)
from tenants.serializers import TenantSerializer
from centers.serializers import (
    AspectoRuedaSerializer, CartaDeLogrosSerializer, EvaluacionRuedaSerializer,
    AsignarEntrenadorSerializer, AsignarStaffSerializer, CourseSerializer, DiaEdicionSerializer,
    EntrenadorEdicionSerializer, EnrollmentSerializer, EntrenadorSerializer, EquipoPLSerializer, FundacionSerializer,
    GenerarDiasSerializer, LegadoSerializer, RecaudoLegadoSerializer,
    LlamadaInvitacionSerializer, LlamadaSeguimientoSerializer, MarcarAsistenciaSerializer, MiembroSerializer, NotaObservadorSerializer,
    PagoSerializer, PersonaSerializer, PiezasAvanzadoSerializer, ProgramarSeguimientoSerializer, ProgramSerializer,
    ReprogramarLlamadaSerializer, RepartirStaffSerializer, datos_prospecto,
)
from .centro import ACOMPANANTES, OFICINA, CentroViewSet, PermisoTenant, Rol


def inscripciones_para_camino():
    """Inscripciones con lo que necesita el camino de la persona: nivel, días y llegadas."""
    return Enrollment.objects.select_related('course__program').prefetch_related('course__dias', 'asistencias')


@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def api_root(request):
    """
    Vista raíz de la API
    """
    return JsonResponse({
        'message': 'API de Centros de Transformación',
        'endpoints': {
            'login': '/api/auth/login/',
            'logout': '/api/auth/logout/',
            'me': '/api/auth/me/',
            'tenants': '/api/tenants/',
            'programs': '/api/programs/',
            'courses': '/api/courses/',
            'enrollments': '/api/enrollments/',
            'entrenadores': '/api/entrenadores/',
            'personas': '/api/personas/',
            'pagos': '/api/pagos/',
            'prospectos': '/api/prospectos/',
            'llamadas_invitacion': '/api/llamadas-invitacion/',
            'dias': '/api/dias/',
            'alertas_desercion': '/api/alertas-desercion/',
            'mi_grupo': '/api/mi-grupo/',
            'notas': '/api/notas/',
            'llamadas_seguimiento': '/api/llamadas-seguimiento/',
            'estudiante': '/api/estudiante/',
            'aspectos_rueda': '/api/aspectos-rueda/',
            'rueda': '/api/rueda/',
            'conversaciones': '/api/conversaciones/',
            'piezas_avanzado': '/api/piezas-avanzado/',
            'fundaciones': '/api/fundaciones/',
            'equipos_pl': '/api/equipos-pl/',
            'legados': '/api/legados/',
            'recaudos_legado': '/api/recaudos-legado/',
            'miembros': '/api/miembros/',
            'cambiar_clave': '/api/auth/cambiar-clave/',
        }
    })


class SimpleTenantViewSet(viewsets.ModelViewSet):
    """Centros: el superadmin ve todos; los demás, solo aquellos donde tienen membresía activa."""
    queryset = Tenant.objects.all()
    serializer_class = TenantSerializer
    permission_classes = [permissions.IsAuthenticated, PermisoTenant]

    def get_queryset(self):
        user = self.request.user
        if user.es_superadmin:
            return Tenant.objects.all()
        return Tenant.objects.filter(
            is_active=True,
            membresias__user=user,
            membresias__is_active=True,
        ).distinct()


class SimpleProgramViewSet(CentroViewSet):
    """Programas del centro. Los gestiona el administrador del centro."""
    queryset = Program.objects.all()
    serializer_class = ProgramSerializer


class SimpleCourseViewSet(CentroViewSet):
    """Ediciones del centro. Las gestiona el administrador del centro.

    El director de una edición reparte y mueve sus grupos de staff o senior.
    """
    queryset = Course.objects.select_related('program', 'director').prefetch_related('entrenadores__entrenador')
    serializer_class = CourseSerializer
    mensaje_protegido = 'La edición tiene pagos o llegadas registradas; no se puede eliminar.'
    roles_por_accion = {
        'asignar_staff': (Rol.ADMIN_CENTRO, Rol.DIRECTOR),
        'repartir_staff': (Rol.ADMIN_CENTRO, Rol.DIRECTOR),
    }

    def exigir_que_la_gestione(self, edicion):
        user = self.request.user
        if not (ve_todos_los_grupos(user, self.centro) or dirige(user, edicion)):
            raise PermissionDenied('Solo el director de la edición o el administrador del centro cambian sus grupos.')

    @action(detail=True, methods=['post', 'delete'])
    def entrenador(self, request, pk=None):
        """POST asigna o cambia el entrenador; DELETE deja la edición sin entrenador."""
        edicion = self.get_object()
        if request.method == 'DELETE':
            EntrenadorEdicion.quitar(edicion)
            return Response(status=status.HTTP_204_NO_CONTENT)

        entrada = AsignarEntrenadorSerializer(data=request.data, context=self.get_serializer_context())
        entrada.is_valid(raise_exception=True)
        periodo = EntrenadorEdicion.asignar(edicion, entrada.validated_data['entrenador'], request.user)
        return Response(EntrenadorEdicionSerializer(periodo).data)

    @action(detail=True, methods=['get'])
    def entrenadores(self, request, pk=None):
        """Historial de entrenadores de la edición, del más reciente al más antiguo."""
        edicion = self.get_object()
        historial = edicion.entrenadores.select_related('entrenador', 'asignado_por')
        return Response(EntrenadorEdicionSerializer(historial, many=True).data)

    @action(detail=True, methods=['get', 'post'])
    def dias(self, request, pk=None):
        """GET lista los días; POST los crea (sin fechas, uno por cada día entre inicio y fin)."""
        edicion = self.get_object()
        if request.method == 'POST':
            entrada = GenerarDiasSerializer(data=request.data, context={'edicion': edicion})
            entrada.is_valid(raise_exception=True)
            existentes = set(edicion.dias.values_list('fecha', flat=True))
            with transaction.atomic():
                DiaEdicion.objects.bulk_create([
                    DiaEdicion(tenant=edicion.tenant, course=edicion, fecha=fecha, numero=0)
                    for fecha in entrada.validated_data['fechas'] if fecha not in existentes
                ])
                DiaEdicion.renumerar(edicion)
        return Response(DiaEdicionSerializer(edicion.dias.order_by('fecha'), many=True).data)

    @action(detail=True, methods=['get'])
    def grupos(self, request, pk=None):
        return Response(grupos_de_edicion(self.get_object()))

    @action(detail=True, methods=['post'], url_path='asignar-staff')
    def asignar_staff(self, request, pk=None):
        """Mueve inscripciones al grupo de un staff, o las deja sin staff."""
        edicion = self.get_object()
        self.exigir_que_la_gestione(edicion)
        entrada = AsignarStaffSerializer(data=request.data, context={'edicion': edicion})
        entrada.is_valid(raise_exception=True)
        entrada.asignar()
        return Response(grupos_de_edicion(edicion))

    @action(detail=True, methods=['post'], url_path='repartir-staff')
    def repartir_staff(self, request, pk=None):
        """Reparte a quienes no tienen staff entre los indicados, equilibrando los grupos."""
        edicion = self.get_object()
        self.exigir_que_la_gestione(edicion)
        entrada = RepartirStaffSerializer(data=request.data, context={'edicion': edicion})
        entrada.is_valid(raise_exception=True)
        repartir(edicion, entrada.validated_data['staff'])
        return Response(grupos_de_edicion(edicion))


class EntrenadorViewSet(CentroViewSet):
    """Directorio de entrenadores del centro. Lo gestiona el administrador del centro."""
    queryset = Entrenador.objects.all()
    serializer_class = EntrenadorSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.request.query_params.get('activos') in ('1', 'true'):
            queryset = queryset.filter(activo=True)
        return queryset

    mensaje_protegido = 'Este entrenador ya llevó ediciones. Desactívalo en lugar de eliminarlo.'


class SimpleEnrollmentViewSet(CentroViewSet):
    """Inscripciones del centro. Las gestionan el administrador y registro."""
    queryset = Enrollment.objects.select_related('student', 'course').prefetch_related('student__personas', 'pagos')
    serializer_class = EnrollmentSerializer
    roles_escritura = (Rol.ADMIN_CENTRO, *OFICINA)
    mensaje_protegido = 'La inscripción tiene pagos, notas o llamadas registradas; no se puede eliminar.'

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params
        if params.get('course'):
            queryset = queryset.filter(course_id=params['course'])
        if params.get('estado_pago'):
            queryset = queryset.filter(estado_pago=params['estado_pago'])
        return queryset


class ProspectoViewSet(CentroViewSet):
    """Personas que pudieron seguir el camino y no se inscribieron, o no continuaron.

    Primero quienes nunca se han llamado y luego los de última llamada más antigua.
    """
    queryset = Persona.objects.select_related('user').prefetch_related(
        Prefetch('user__enrollments', queryset=inscripciones_para_camino()),
        Prefetch('llamadas_invitacion', queryset=LlamadaInvitacion.objects.order_by('-fecha')),
    )
    http_method_names = ['get', 'head', 'options']

    def get_queryset(self):
        queryset = super().get_queryset()
        texto = self.request.query_params.get('q', '').strip()
        if texto:
            queryset = queryset.filter(
                Q(user__first_name__icontains=texto) | Q(user__last_name__icontains=texto)
                | Q(user__email__icontains=texto) | Q(celular__icontains=texto)
            )
        return queryset

    def list(self, request, *args, **kwargs):
        params = request.query_params
        filas = []
        for persona in self.get_queryset():
            camino = camino_de(persona)
            if camino.etapa != Etapa.PROSPECTO:
                continue
            if params.get('nivel') and camino.siguiente_nivel != params['nivel']:
                continue
            if params.get('motivo') and camino.motivo != params['motivo']:
                continue
            fila = datos_prospecto(persona, camino)
            if params.get('sin_llamar') in ('1', 'true') and fila['llamadas']:
                continue
            filas.append(fila)

        filas.sort(key=lambda f: (f['ultima_llamada'] is not None, f['ultima_llamada'] and f['ultima_llamada']['fecha']))
        pagina = self.paginate_queryset(filas)
        return self.get_paginated_response(pagina)

    def retrieve(self, request, *args, **kwargs):
        raise MethodNotAllowed(request.method)


class LlamadaInvitacionViewSet(CentroViewSet):
    """Llamadas de invitación a prospectos. Las anotan el administrador y registro."""
    queryset = LlamadaInvitacion.objects.select_related('registrado_por', 'edicion_invitada')
    serializer_class = LlamadaInvitacionSerializer
    roles_escritura = (Rol.ADMIN_CENTRO, *OFICINA)
    http_method_names = ['get', 'post', 'delete', 'head', 'options']

    def get_queryset(self):
        queryset = super().get_queryset()
        persona = self.request.query_params.get('persona')
        return queryset.filter(persona_id=persona) if persona else queryset

    def perform_create(self, serializer):
        serializer.save(tenant=self.centro, registrado_por=self.request.user)

    def perform_destroy(self, instance):
        user = self.request.user
        propia = instance.registrado_por_id == user.id
        if not (propia or user.es_superadmin or user.tiene_rol(self.centro, Rol.ADMIN_CENTRO)):
            raise PermissionDenied('Solo quien la anotó o el administrador del centro elimina la llamada.')
        instance.delete()


class DiaEdicionViewSet(CentroViewSet):
    """Días de las ediciones y su planilla de llegada.

    Los días los crea y borra el administrador del centro. La llegada la marcan oficina, staff y el administrador.
    """
    queryset = DiaEdicion.objects.select_related('course')
    serializer_class = DiaEdicionSerializer
    http_method_names = ['get', 'post', 'delete', 'head', 'options']
    roles_por_accion = {'marcar': (Rol.ADMIN_CENTRO, *OFICINA, *ACOMPANANTES)}
    mensaje_protegido = 'Este día ya tiene llegadas registradas; no se puede eliminar.'

    def get_queryset(self):
        queryset = super().get_queryset()
        course = self.request.query_params.get('course')
        return queryset.filter(course_id=course) if course else queryset

    def create(self, request, *args, **kwargs):
        raise MethodNotAllowed(request.method, detail='Crea los días desde la edición: /api/courses/{id}/dias/.')

    def perform_destroy(self, instance):
        edicion = instance.course
        super().perform_destroy(instance)
        DiaEdicion.renumerar(edicion)

    @action(detail=True, methods=['get'])
    def planilla(self, request, pk=None):
        return Response(planilla_del_dia(self.get_object()))

    @action(detail=True, methods=['post'])
    def marcar(self, request, pk=None):
        """Marca o quita la llegada a la oficina o la entrada a la sala de una persona."""
        dia = self.get_object()
        entrada = MarcarAsistenciaSerializer(data=request.data, context={'dia': dia})
        entrada.is_valid(raise_exception=True)
        entrada.registrar(request.user)
        return Response(planilla_del_dia(dia))


class AlertaDesercionViewSet(CentroViewSet):
    """Quienes pueden entrar y faltaron a algún día ya cerrado. `?course=` revisa una edición."""
    queryset = Course.objects.all()
    http_method_names = ['get', 'head', 'options']

    def list(self, request, *args, **kwargs):
        if self.centro is None:
            raise ValidationError({'detail': 'Indica el centro en el encabezado X-Centro.'})
        alertas = alertas_de_desercion(self.centro, course_id=request.query_params.get('course'))
        tipo = request.query_params.get('tipo')
        if tipo:
            alertas = [a for a in alertas if a['tipo'] == tipo]
        return Response({'count': len(alertas), 'results': alertas})

    def retrieve(self, request, *args, **kwargs):
        raise MethodNotAllowed(request.method)


SEGUIMIENTO = (Rol.ADMIN_CENTRO, *ACOMPANANTES, Rol.DIRECTOR)


def ve_todos_los_grupos(user, centro):
    return user.es_superadmin or user.tiene_rol(centro, Rol.ADMIN_CENTRO)


def de_su_grupo(user, centro, inscripcion='inscripcion'):
    """Lo de las inscripciones que acompaña como staff o senior, o de las ediciones que dirige."""
    return Q(**{f'{inscripcion}__staff': user}) | Q(**{f'{inscripcion}__course__in': ediciones_que_dirige(user, centro)})


def gestiona(user, centro, inscripcion):
    return ve_todos_los_grupos(user, centro) or inscripcion.staff_id == user.id or dirige(user, inscripcion.course)


class MiGrupoViewSet(CentroViewSet):
    """Estudiantes a cargo de quien consulta, de la edición más reciente a la más antigua. `?course=` filtra."""
    queryset = Enrollment.objects.all()
    http_method_names = ['get', 'head', 'options']
    roles_lectura = (Rol.ADMIN_CENTRO, *ACOMPANANTES)

    def list(self, request, *args, **kwargs):
        if self.centro is None:
            raise ValidationError({'detail': 'Indica el centro en el encabezado X-Centro.'})
        inscripciones = inscripciones_del_grupo().filter(tenant=self.centro, staff=request.user)
        if request.query_params.get('course'):
            inscripciones = inscripciones.filter(course_id=request.query_params['course'])
        inscripciones = inscripciones.order_by('-course__start_date', 'student__first_name', 'student__last_name')
        filas = [datos_estudiante(i) for i in inscripciones]
        return Response({'count': len(filas), 'results': filas})

    def retrieve(self, request, *args, **kwargs):
        raise MethodNotAllowed(request.method)


class NotaObservadorViewSet(CentroViewSet):
    """Notas del observador. El staff ve y escribe las de su grupo; el director, las de sus ediciones;
    el administrador, todas.

    Solo quien la escribió o el administrador del centro la elimina.
    """
    queryset = NotaObservador.objects.select_related('autor', 'inscripcion__course')
    serializer_class = NotaObservadorSerializer
    roles_lectura = SEGUIMIENTO
    roles_escritura = SEGUIMIENTO
    http_method_names = ['get', 'post', 'delete', 'head', 'options']

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if not ve_todos_los_grupos(user, self.centro):
            queryset = queryset.filter(de_su_grupo(user, self.centro))
        params = self.request.query_params
        if params.get('inscripcion'):
            queryset = queryset.filter(inscripcion_id=params['inscripcion'])
        if params.get('persona'):
            queryset = queryset.filter(inscripcion__student__personas__id=params['persona'])
        return queryset

    def perform_create(self, serializer):
        user = self.request.user
        if not gestiona(user, self.centro, serializer.validated_data['inscripcion']):
            raise PermissionDenied('Solo puedes anotar a estudiantes de tu grupo.')
        serializer.save(tenant=self.centro, autor=user)

    def perform_destroy(self, instance):
        user = self.request.user
        if not (instance.autor_id == user.id or ve_todos_los_grupos(user, self.centro)):
            raise PermissionDenied('Solo quien la escribió o el administrador del centro elimina la nota.')
        instance.delete()


class LlamadaSeguimientoViewSet(CentroViewSet):
    """Calendario de llamadas de seguimiento. El staff ve y agenda las de su grupo; el director, las de sus
    ediciones; el administrador, todas.

    Filtros: `?desde=` y `?hasta=` (fechas, hora de Bogotá), `?estado=`, `?staff=`, `?inscripcion=`, `?course=`.
    """
    queryset = LlamadaSeguimiento.objects.select_related(
        'inscripcion__student', 'inscripcion__course', 'staff', 'reprogramacion',
    ).prefetch_related('inscripcion__student__personas')
    serializer_class = LlamadaSeguimientoSerializer
    roles_lectura = SEGUIMIENTO
    roles_escritura = SEGUIMIENTO
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']
    pagination_class = None

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if not ve_todos_los_grupos(user, self.centro):
            queryset = queryset.filter(Q(staff=user) | de_su_grupo(user, self.centro))
        params = self.request.query_params
        zona = timezone.get_current_timezone()
        try:
            if params.get('desde'):
                queryset = queryset.filter(fecha_hora__gte=datetime.combine(date.fromisoformat(params['desde']), time.min, zona))
            if params.get('hasta'):
                queryset = queryset.filter(fecha_hora__lt=datetime.combine(date.fromisoformat(params['hasta']), time.min, zona))
        except ValueError:
            raise ValidationError({'detail': 'Las fechas van en formato AAAA-MM-DD.'})
        for campo, filtro in (('estado', 'estado'), ('staff', 'staff_id'), ('inscripcion', 'inscripcion_id'), ('course', 'inscripcion__course_id')):
            if params.get(campo):
                queryset = queryset.filter(**{filtro: params[campo]})
        return queryset

    def exigir_grupo(self, inscripcion):
        if not gestiona(self.request.user, self.centro, inscripcion):
            raise PermissionDenied('Solo agendas llamadas de estudiantes de tu grupo.')

    def perform_create(self, serializer):
        self.exigir_grupo(serializer.validated_data['inscripcion'])
        serializer.save(tenant=self.centro, creada_por=self.request.user)

    def perform_destroy(self, instance):
        if instance.estado != LlamadaSeguimiento.Estado.PROGRAMADA:
            raise ValidationError({'detail': 'Solo se elimina una llamada programada; las demás quedan en el historial.'})
        user = self.request.user
        if not (instance.creada_por_id == user.id or ve_todos_los_grupos(user, self.centro)):
            raise PermissionDenied('Solo quien la agendó o el administrador del centro elimina la llamada.')
        instance.delete()

    @action(detail=False, methods=['post'])
    def programar(self, request):
        """Agenda la serie de llamadas de un estudiante hasta el siguiente encuentro."""
        entrada = ProgramarSeguimientoSerializer(data=request.data, context=self.get_serializer_context())
        entrada.is_valid(raise_exception=True)
        self.exigir_grupo(entrada.validated_data['inscripcion'])
        creadas = entrada.crear(request.user)
        llamadas = self.get_queryset().filter(pk__in=[c.pk for c in creadas])
        return Response(
            {'hasta': entrada.validated_data['hasta'], 'llamadas': self.get_serializer(llamadas, many=True).data},
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=['post'])
    def reprogramar(self, request, pk=None):
        """Agenda de nuevo una llamada que no se realizó. La original queda como no realizada."""
        llamada = self.get_object()
        entrada = ReprogramarLlamadaSerializer(data=request.data, context={'llamada': llamada})
        entrada.is_valid(raise_exception=True)
        nueva = entrada.crear(request.user)
        return Response(self.get_serializer(self.get_queryset().get(pk=nueva.pk)).data, status=status.HTTP_201_CREATED)


class PagoViewSet(CentroViewSet):
    """Abonos de las inscripciones. Oficina los registra; solo el administrador del centro los elimina."""
    queryset = Pago.objects.select_related('registrado_por')
    serializer_class = PagoSerializer
    roles_escritura = (Rol.ADMIN_CENTRO, *OFICINA)
    http_method_names = ['get', 'post', 'delete', 'head', 'options']

    def get_queryset(self):
        queryset = super().get_queryset()
        inscripcion = self.request.query_params.get('inscripcion')
        return queryset.filter(inscripcion_id=inscripcion) if inscripcion else queryset

    def perform_create(self, serializer):
        serializer.save(tenant=self.centro, registrado_por=self.request.user)

    def perform_destroy(self, instance):
        user = self.request.user
        if not (user.es_superadmin or user.tiene_rol(self.centro, Rol.ADMIN_CENTRO)):
            raise PermissionDenied('Solo el administrador del centro elimina pagos.')
        inscripcion = instance.inscripcion
        with transaction.atomic():
            instance.delete()
            inscripcion.actualizar_estado_pago()


class PersonaViewSet(CentroViewSet):
    """Fichas de las personas del centro. Las mantienen el administrador y registro.

    No se eliminan: la persona se conserva aunque deje de inscribirse.
    """
    queryset = Persona.objects.select_related('user').prefetch_related(
        Prefetch('user__enrollments', queryset=inscripciones_para_camino()),
    )
    serializer_class = PersonaSerializer
    roles_escritura = (Rol.ADMIN_CENTRO, *OFICINA)
    http_method_names = ['get', 'post', 'patch', 'head', 'options']

    def get_queryset(self):
        queryset = super().get_queryset()
        texto = self.request.query_params.get('q', '').strip()
        if texto:
            queryset = queryset.filter(
                Q(user__first_name__icontains=texto) | Q(user__last_name__icontains=texto)
                | Q(user__email__icontains=texto) | Q(celular__icontains=texto)
                | Q(documento__icontains=texto) | Q(angel_nombre__icontains=texto)
            )
        return queryset

    @action(detail=True, methods=['post'])
    def acceso(self, request, pk=None):
        """Genera una contraseña nueva para que la persona entre a su pantalla. Se muestra una sola vez."""
        persona = self.get_object()
        try:
            clave = dar_acceso(persona)
        except AccesoNoPermitido as error:
            raise ValidationError({'detail': str(error)})
        return Response({'email': persona.user.email, 'clave': clave})


class AspectoRuedaViewSet(CentroViewSet):
    """Aspectos de la rueda de la vida del centro. Los ajusta el administrador; todos los consultan."""
    queryset = AspectoRueda.objects.all()
    serializer_class = AspectoRuedaSerializer
    roles_lectura = (Rol.ADMIN_CENTRO, *OFICINA, *ACOMPANANTES, Rol.ESTUDIANTE)
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']
    pagination_class = None
    mensaje_protegido = 'Este aspecto ya tiene declaraciones o puntajes. Desactívalo en lugar de eliminarlo.'

    def list(self, request, *args, **kwargs):
        if self.centro is not None:
            AspectoRueda.del_centro(self.centro)
        return super().list(request, *args, **kwargs)


class RuedaViewSet(CentroViewSet):
    """Rueda de la vida de una persona: su carta de logros y sus puntajes en el tiempo.

    El estudiante ve y escribe la suya (sin `?persona=`); el staff, la de las personas de su grupo;
    el director, la de las personas de sus ediciones; el administrador, la de cualquiera.
    """
    queryset = Persona.objects.select_related('user')
    http_method_names = ['get', 'post', 'head', 'options']
    roles_lectura = (*SEGUIMIENTO, Rol.ESTUDIANTE)
    roles_escritura = (*SEGUIMIENTO, Rol.ESTUDIANTE)

    def persona(self):
        if self.centro is None:
            raise ValidationError({'detail': 'Indica el centro en el encabezado X-Centro.'})
        user = self.request.user
        persona_id = self.request.query_params.get('persona') or self.request.data.get('persona')
        if not persona_id:
            persona = Persona.objects.filter(tenant=self.centro, user=user).select_related('user').first()
            if persona is None or not es_la_persona(user, persona):
                raise ValidationError({'persona': 'Indica de quién es la rueda.'})
            return persona
        persona = self.get_queryset().filter(pk=persona_id).first()
        if persona is None:
            raise NotFound('Persona no encontrada.')
        if not (es_la_persona(user, persona) or puede_acompanar(user, persona)):
            raise PermissionDenied('Solo ves la rueda de las personas de tu grupo.')
        return persona

    def list(self, request, *args, **kwargs):
        return Response(datos_rueda(self.persona()))

    def retrieve(self, request, *args, **kwargs):
        raise MethodNotAllowed(request.method)

    def create(self, request, *args, **kwargs):
        raise MethodNotAllowed(request.method)

    @action(detail=False, methods=['post'])
    def carta(self, request):
        """Guarda las declaraciones de los aspectos indicados."""
        persona = self.persona()
        entrada = CartaDeLogrosSerializer(data=request.data, context={'persona': persona})
        entrada.is_valid(raise_exception=True)
        guardar_carta(persona, entrada.validated_data['declaraciones'])
        return Response(datos_rueda(persona))

    @action(detail=False, methods=['post'])
    def evaluaciones(self, request):
        """Registra una puntuación nueva de todos los aspectos. No cambia las anteriores."""
        persona = self.persona()
        entrada = EvaluacionRuedaSerializer(data=request.data, context={'persona': persona})
        entrada.is_valid(raise_exception=True)
        registrar_evaluacion(persona, entrada.validated_data['puntajes'], request.user)
        return Response(datos_rueda(persona), status=status.HTTP_201_CREATED)


class ConversacionViewSet(CentroViewSet):
    """Mensajes del staff con su grupo: una conversación directa por estudiante y una de grupo por edición.

    El administrador puede revisar todas con `?todas=1` (y `?course=`), y el director las de sus ediciones,
    pero solo escriben los participantes.
    """
    queryset = Conversacion.objects.select_related('course', 'staff', 'inscripcion__student')
    http_method_names = ['get', 'post', 'head', 'options']
    roles_lectura = (*SEGUIMIENTO, Rol.ESTUDIANTE)
    roles_escritura = (*SEGUIMIENTO, Rol.ESTUDIANTE)
    LARGO_MAXIMO = 4000

    def list(self, request, *args, **kwargs):
        if self.centro is None:
            raise ValidationError({'detail': 'Indica el centro en el encabezado X-Centro.'})
        user = request.user
        params = request.query_params
        if params.get('todas') in ('1', 'true') and ve_todos_los_grupos(user, self.centro):
            conversaciones = self.get_queryset()
        elif params.get('todas') in ('1', 'true') and user.tiene_rol(self.centro, Rol.DIRECTOR):
            conversaciones = self.get_queryset().filter(
                Q(course__in=ediciones_que_dirige(user, self.centro)) | Q(pk__in=asegurar_conversaciones(user, self.centro)),
            )
        else:
            conversaciones = asegurar_conversaciones(user, self.centro)
        if params.get('course'):
            conversaciones = conversaciones.filter(course_id=params['course'])
        return Response(resumen_conversaciones(user, conversaciones))

    def retrieve(self, request, *args, **kwargs):
        raise MethodNotAllowed(request.method)

    def create(self, request, *args, **kwargs):
        raise MethodNotAllowed(request.method, detail='Las conversaciones se crean solas a partir de los grupos.')

    @action(detail=True, methods=['get', 'post'])
    def mensajes(self, request, pk=None):
        """GET trae los mensajes (`?despues=<id>` solo los nuevos) y marca leído; POST envía uno."""
        conversacion = self.get_object()
        user = request.user
        if request.method == 'POST':
            if not participa(user, conversacion):
                raise PermissionDenied('Solo escriben el staff y las personas de su grupo.')
            texto = (request.data.get('texto') or '').strip()
            if not texto:
                raise ValidationError({'texto': 'Escribe el mensaje.'})
            if len(texto) > self.LARGO_MAXIMO:
                raise ValidationError({'texto': f'El mensaje no puede pasar de {self.LARGO_MAXIMO} caracteres.'})
            mensaje = Mensaje.objects.create(tenant=conversacion.tenant, conversacion=conversacion, autor=user, texto=texto)
            return Response(datos_mensaje(mensaje, user), status=status.HTTP_201_CREATED)
        if not puede_leer(user, conversacion):
            raise PermissionDenied('No participas en esta conversación.')
        try:
            despues = int(request.query_params.get('despues') or 0)
        except ValueError:
            raise ValidationError({'despues': 'Debe ser el id de un mensaje.'})
        return Response(mensajes_de(conversacion, user, despues))


class PiezasAvanzadoViewSet(CentroViewSet):
    """Piezas del Avanzado. Las escriben el staff del grupo, el director de la edición y el administrador;
    el estudiante ve las suyas."""
    queryset = PiezasAvanzado.objects.select_related('inscripcion__student', 'inscripcion__course', 'actualizado_por')
    serializer_class = PiezasAvanzadoSerializer
    roles_lectura = (*SEGUIMIENTO, Rol.ESTUDIANTE)
    roles_escritura = SEGUIMIENTO
    http_method_names = ['get', 'post', 'patch', 'head', 'options']
    pagination_class = None

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if not ve_todos_los_grupos(user, self.centro):
            queryset = queryset.filter(de_su_grupo(user, self.centro) | Q(inscripcion__student=user))
        inscripcion = self.request.query_params.get('inscripcion')
        return queryset.filter(inscripcion_id=inscripcion) if inscripcion else queryset

    def exigir_grupo(self, inscripcion):
        if not gestiona(self.request.user, self.centro, inscripcion):
            raise PermissionDenied('Solo escribes las piezas de estudiantes de tu grupo.')

    def perform_create(self, serializer):
        self.exigir_grupo(serializer.validated_data['inscripcion'])
        serializer.save(tenant=self.centro, actualizado_por=self.request.user)

    def perform_update(self, serializer):
        self.exigir_grupo(serializer.instance.inscripcion)
        serializer.save(actualizado_por=self.request.user)


class EstudianteViewSet(CentroViewSet):
    """Pantalla del estudiante: sus entrenamientos, su pago y sus llamadas pendientes con el staff."""
    queryset = Enrollment.objects.none()
    http_method_names = ['get', 'head', 'options']
    roles_lectura = (Rol.ESTUDIANTE,)

    def list(self, request, *args, **kwargs):
        if self.centro is None:
            raise ValidationError({'detail': 'Indica el centro en el encabezado X-Centro.'})
        return Response(inicio_del_estudiante(self.centro, request.user))

    def retrieve(self, request, *args, **kwargs):
        raise MethodNotAllowed(request.method)


def con_total(queryset, camino):
    return queryset.annotate(total_recaudado=Coalesce(Sum(camino), 0))


class FundacionViewSet(CentroViewSet):
    """Fundaciones que reciben los legados del PL, con lo recaudado para cada una."""
    queryset = Fundacion.objects.all()
    serializer_class = FundacionSerializer
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']
    pagination_class = None
    mensaje_protegido = 'Esta fundación ya recibe legados. Desactívala en lugar de eliminarla.'

    def get_queryset(self):
        queryset = con_total(super().get_queryset(), 'legados__recaudos__valor')
        return queryset.filter(activa=True) if self.request.query_params.get('activa') else queryset


class EquipoPLViewSet(CentroViewSet):
    """Equipos de las ediciones del Programa de Liderazgo y sus integrantes."""
    queryset = EquipoPL.objects.select_related('course')
    serializer_class = EquipoPLSerializer
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']
    pagination_class = None
    mensaje_protegido = 'Este equipo ya tiene legados. Elimínalos antes de eliminar el equipo.'

    def get_queryset(self):
        queryset = con_total(super().get_queryset(), 'legados__recaudos__valor').prefetch_related('integrantes__student')
        course = self.request.query_params.get('course')
        return queryset.filter(course_id=course) if course else queryset


class LegadoViewSet(CentroViewSet):
    """Legados de los equipos del PL, con el total de inspiración o enrolamiento recolectado."""
    queryset = Legado.objects.select_related('equipo__course', 'fundacion')
    serializer_class = LegadoSerializer
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']
    pagination_class = None
    mensaje_protegido = 'Este legado ya tiene recaudos. Elimínalos antes de eliminar el legado.'

    def get_queryset(self):
        queryset = con_total(super().get_queryset(), 'recaudos__valor')
        filtros = {
            'equipo_id': self.request.query_params.get('equipo'),
            'equipo__course_id': self.request.query_params.get('course'),
            'fundacion_id': self.request.query_params.get('fundacion'),
        }
        return queryset.filter(**{campo: valor for campo, valor in filtros.items() if valor})


class RecaudoLegadoViewSet(CentroViewSet):
    """Recaudos de un legado. Los registra oficina o el administrador."""
    queryset = RecaudoLegado.objects.select_related('registrado_por')
    serializer_class = RecaudoLegadoSerializer
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']
    roles_escritura = (Rol.ADMIN_CENTRO, *OFICINA)
    pagination_class = None

    def get_queryset(self):
        queryset = super().get_queryset()
        legado = self.request.query_params.get('legado')
        return queryset.filter(legado_id=legado) if legado else queryset

    def perform_create(self, serializer):
        serializer.save(tenant=self.centro, registrado_por=self.request.user)


class MiembroViewSet(CentroViewSet):
    """Equipo del centro: oficina, staff y senior. Solo lo gestiona el administrador del centro.

    Nadie se elimina: quitarle todos los roles le quita el acceso y conserva su historial.
    """
    queryset = get_user_model().objects.all()
    serializer_class = MiembroSerializer
    roles_lectura = (Rol.ADMIN_CENTRO,)
    http_method_names = ['get', 'post', 'patch', 'head', 'options']
    pagination_class = None

    def get_queryset(self):
        if self.centro is None:
            raise ValidationError({'detail': 'Indica el centro en el encabezado X-Centro.'})
        return miembros_del_equipo(self.centro).prefetch_related('membresias')

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({**serializer.data, 'clave': serializer.clave}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def clave(self, request, pk=None):
        """Le pone una contraseña nueva a la persona y cierra sus sesiones. Se muestra una sola vez."""
        user = self.get_object()
        if not la_gestiona_el_centro(user, self.centro):
            raise ValidationError(
                {'detail': 'Esta cuenta también se usa fuera de este centro o lo administra; su contraseña la cambia la persona.'}
            )
        return Response({'email': user.email, 'clave': clave_nueva(user)})
