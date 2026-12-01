"""Planilla de llegada de un día: quién llegó a la oficina, quién entró a la sala y quién faltó."""

from .models import Asistencia, Enrollment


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
