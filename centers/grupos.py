"""Grupos de staff: qué estudiantes de cada edición acompaña cada staff."""

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Count, Q

from tenants.models import Membresia

from .asistencia import asistencia_de
from .models import Enrollment, NotaObservador

NO_CUENTAN = ('rejected', 'dropped')


def staff_del_centro(tenant):
    """Usuarios con membresía de staff activa en el centro."""
    return get_user_model().objects.filter(
        membresias__tenant=tenant, membresias__role=Membresia.Rol.STAFF, membresias__is_active=True,
    ).distinct().order_by('first_name', 'last_name', 'email')


def nombre_de(user):
    return user.get_full_name() or user.email


def inscripciones_del_grupo():
    """Inscripciones activas con lo necesario para mostrarlas en un grupo."""
    return (
        Enrollment.objects.exclude(status__in=NO_CUENTAN)
        .select_related('student', 'course__program', 'staff')
        .prefetch_related('student__personas', 'course__dias', 'asistencias')
        .annotate(
            total_notas=Count('notas_observador'),
            faltas=Count('notas_observador', filter=Q(notas_observador__tipo=NotaObservador.Tipo.FALTA)),
        )
        .order_by('student__first_name', 'student__last_name')
    )


def datos_estudiante(inscripcion, hoy=None):
    persona = next((p for p in inscripcion.student.personas.all() if p.tenant_id == inscripcion.tenant_id), None)
    asistencia = asistencia_de(inscripcion, hoy)
    return {
        'inscripcion': inscripcion.id,
        'persona': persona.id if persona else None,
        'nombre': nombre_de(inscripcion.student),
        'celular': persona.celular if persona else '',
        'angel_nombre': persona.angel_nombre if persona else '',
        'angel_celular': persona.angel_celular if persona else '',
        'course': inscripcion.course_id,
        'course_name': inscripcion.course.name,
        'nivel': inscripcion.course.program.nivel,
        'estado_pago': inscripcion.estado_pago,
        'staff': inscripcion.staff_id,
        'dias_cerrados': len(asistencia.cerrados),
        'dias_faltados': len(asistencia.faltados),
        'notas': inscripcion.total_notas,
        'faltas': inscripcion.faltas,
    }


def grupos_de_edicion(edicion, hoy=None):
    """Cada staff del centro con sus estudiantes en la edición, y los que aún no tienen staff."""
    estudiantes = [datos_estudiante(i, hoy) for i in inscripciones_del_grupo().filter(course=edicion)]
    grupos = [
        {
            'staff': staff.id,
            'nombre': nombre_de(staff),
            'email': staff.email,
            'estudiantes': [e for e in estudiantes if e['staff'] == staff.id],
        }
        for staff in staff_del_centro(edicion.tenant)
    ]
    con_grupo = {g['staff'] for g in grupos}
    return {
        'course': edicion.id,
        'course_name': edicion.name,
        'grupos': grupos,
        'sin_asignar': [e for e in estudiantes if e['staff'] not in con_grupo],
    }


def repartir(edicion, staff):
    """Reparte a quienes no tienen staff entre `staff`, empezando por el grupo más pequeño."""
    ids = [s.id for s in staff]
    with transaction.atomic():
        activas = Enrollment.objects.select_for_update().filter(course=edicion).exclude(status__in=NO_CUENTAN)
        tamanos = {staff_id: 0 for staff_id in ids}
        for staff_id in activas.filter(staff_id__in=ids).values_list('staff_id', flat=True):
            tamanos[staff_id] += 1
        pendientes = activas.filter(
            Q(staff__isnull=True) | ~Q(staff__in=staff_del_centro(edicion.tenant).values('id'))
        ).order_by('student__first_name', 'student__last_name', 'id')
        for inscripcion in pendientes:
            elegido = min(ids, key=lambda staff_id: (tamanos[staff_id], ids.index(staff_id)))
            Enrollment.objects.filter(pk=inscripcion.pk).update(staff_id=elegido)
            tamanos[elegido] += 1
