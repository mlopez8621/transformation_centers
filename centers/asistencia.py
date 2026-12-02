"""Llegada de cada día y alertas de deserción.

Un día cuenta como asistido cuando la persona llegó a la oficina. Un día está cerrado cuando su fecha ya pasó.
"""

from dataclasses import dataclass, field
from datetime import timedelta

from django.utils import timezone

from .models import Asistencia, Course, Enrollment


@dataclass
class AsistenciaInscripcion:
    dias: list = field(default_factory=list)
    cerrados: list = field(default_factory=list)
    asistidos: list = field(default_factory=list)
    faltados: list = field(default_factory=list)

    @property
    def completa(self):
        """No faltó a ningún día cerrado. Una edición sin días registrados se da por completa."""
        return not self.faltados


class TipoAlerta:
    NO_VOLVIO = 'NO_VOLVIO'
    NUNCA_LLEGO = 'NUNCA_LLEGO'
    INTERMITENTE = 'INTERMITENTE'


def asistencia_de(inscripcion, hoy=None):
    """Usa los días de la edición y las asistencias precargados, si los hay."""
    hoy = hoy or timezone.localdate()
    dias = sorted(inscripcion.course.dias.all(), key=lambda d: d.fecha)
    llegadas = {a.dia_id for a in inscripcion.asistencias.all() if a.llego_oficina}
    cerrados = [d for d in dias if d.fecha < hoy]
    return AsistenciaInscripcion(
        dias=dias,
        cerrados=cerrados,
        asistidos=[d for d in dias if d.id in llegadas],
        faltados=[d for d in cerrados if d.id not in llegadas],
    )


def tipo_de_alerta(asistencia):
    """No volvió: faltó al último día cerrado tras haber venido. Intermitente: faltó y luego regresó."""
    if not asistencia.faltados:
        return None
    if not asistencia.asistidos:
        return TipoAlerta.NUNCA_LLEGO
    if asistencia.cerrados[-1] in asistencia.faltados:
        return TipoAlerta.NO_VOLVIO
    return TipoAlerta.INTERMITENTE


def _dia(dia):
    return {'id': dia.id, 'numero': dia.numero, 'fecha': dia.fecha, 'bloque': dia.bloque}


def alertas_de_desercion(tenant, course_id=None, hoy=None, dias_atras=30):
    """Personas que pueden entrar y faltaron a algún día ya cerrado.

    Sin edición, revisa las que tuvieron algún día cerrado en los últimos `dias_atras` días.
    Quien ya se marcó como «no continuó» sale de la lista: ya está en prospectos.
    """
    hoy = hoy or timezone.localdate()
    ediciones = Course.objects.filter(tenant=tenant)
    if course_id:
        ediciones = ediciones.filter(pk=course_id)
    else:
        ediciones = ediciones.filter(
            dias__fecha__gte=hoy - timedelta(days=dias_atras), dias__fecha__lt=hoy,
        ).distinct()

    inscripciones = (
        Enrollment.objects.filter(course__in=ediciones)
        .exclude(status__in=('dropped', 'rejected'))
        .exclude(estado_pago=Enrollment.EstadoPago.PENDIENTE)
        .select_related('student', 'course')
        .prefetch_related('course__dias', 'student__personas', 'asistencias')
        .order_by('course__start_date', 'student__first_name')
    )

    alertas = []
    for inscripcion in inscripciones:
        asistencia = asistencia_de(inscripcion, hoy)
        tipo = tipo_de_alerta(asistencia)
        if tipo is None:
            continue
        persona = _persona_del_centro(inscripcion)
        alertas.append({
            'tipo': tipo,
            'inscripcion': inscripcion.id,
            'persona': persona.id if persona else None,
            'nombre': inscripcion.student.get_full_name() or inscripcion.student.email,
            'celular': persona.celular if persona else '',
            'angel_nombre': persona.angel_nombre if persona else '',
            'angel_celular': persona.angel_celular if persona else '',
            'course': inscripcion.course_id,
            'course_name': inscripcion.course.name,
            'dias_totales': len(asistencia.dias),
            'dias_asistidos': len(asistencia.asistidos),
            'faltados': [_dia(d) for d in asistencia.faltados],
            'ultimo_asistido': _dia(asistencia.asistidos[-1]) if asistencia.asistidos else None,
        })
    orden = {TipoAlerta.NO_VOLVIO: 0, TipoAlerta.NUNCA_LLEGO: 1, TipoAlerta.INTERMITENTE: 2}
    alertas.sort(key=lambda a: orden[a['tipo']])
    return alertas


def _persona_del_centro(inscripcion):
    return next((p for p in inscripcion.student.personas.all() if p.tenant_id == inscripcion.tenant_id), None)


def _fila(inscripcion, asistencia):
    persona = _persona_del_centro(inscripcion)
    return {
        'inscripcion': inscripcion.id,
        'persona': persona.id if persona else None,
        'nombre': inscripcion.student.get_full_name() or inscripcion.student.email,
        'celular': persona.celular if persona else '',
        'estado_pago': inscripcion.estado_pago,
        'puede_ingresar': inscripcion.puede_ingresar,
        'no_continuo': inscripcion.status == 'dropped',
        'llego_oficina': asistencia.llego_oficina if asistencia else None,
        'oficina_por': asistencia.oficina_por.email if asistencia and asistencia.oficina_por else None,
        'entro_sala': asistencia.entro_sala if asistencia else None,
        'sala_por': asistencia.sala_por.email if asistencia and asistencia.sala_por else None,
    }


def planilla_del_dia(dia):
    """Esperados son quienes pueden entrar (pago completo o acuerdo) y siguen en la edición.

    Faltaron es la lista, con nombre y celular, de los esperados que no llegaron a la oficina.
    """
    inscripciones = (
        Enrollment.objects.filter(course=dia.course)
        .exclude(status='rejected')
        .select_related('student')
        .prefetch_related('student__personas')
        .order_by('student__first_name', 'student__last_name')
    )
    asistencias = {
        a.inscripcion_id: a
        for a in Asistencia.objects.filter(dia=dia).select_related('oficina_por', 'sala_por')
    }

    personas = [_fila(i, asistencias.get(i.id)) for i in inscripciones]
    esperados = [f for f in personas if f['puede_ingresar'] and not f['no_continuo']]
    faltaron = [f for f in esperados if f['llego_oficina'] is None]
    return {
        'dia': {
            'id': dia.id,
            'numero': dia.numero,
            'fecha': dia.fecha,
            'bloque': dia.bloque,
            'course': dia.course_id,
            'course_name': dia.course.name,
        },
        'resumen': {
            'esperados': len(esperados),
            'en_oficina': sum(1 for f in personas if f['llego_oficina']),
            'en_sala': sum(1 for f in personas if f['entro_sala']),
            'faltaron': len(faltaron),
            'sin_pago': sum(1 for f in personas if not f['puede_ingresar']),
        },
        'personas': personas,
        'faltaron': faltaron,
    }
