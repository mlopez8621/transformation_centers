"""Lo que ve el estudiante en su pantalla y cómo se le da acceso."""

import secrets
from datetime import timedelta

from django.utils import timezone

from tenants.models import Membresia

from .grupos import NO_CUENTAN, nombre_de
from .models import Enrollment, LlamadaSeguimiento, Persona, PiezasAvanzado

ALFABETO_CLAVE = 'abcdefghjkmnpqrstuvwxyz23456789'
LARGO_CLAVE = 10
LLAMADAS_RECIENTES = 5


class AccesoNoPermitido(Exception):
    pass


def generar_clave():
    return ''.join(secrets.choice(ALFABETO_CLAVE) for _ in range(LARGO_CLAVE))


def clave_nueva(user):
    """Le pone una contraseña generada, activa la cuenta y cierra sus sesiones abiertas. Devuelve la clave."""
    clave = generar_clave()
    user.set_password(clave)
    user.is_active = True
    user.save(update_fields=['password', 'is_active'])
    user.tokens_sesion.all().delete()
    return clave


def dar_acceso(persona):
    """Le pone una contraseña nueva a la persona y la deja como estudiante del centro. Devuelve la clave.

    No toca a quien tiene otro rol o es superadmin: esa cuenta no es solo de estudiante.
    """
    user = persona.user
    otros_roles = user.membresias.exclude(role=Membresia.Rol.ESTUDIANTE).exists()
    if user.is_superuser or user.is_staff or otros_roles:
        raise AccesoNoPermitido('Esta persona tiene otro rol en la aplicación; su contraseña la cambia ella misma.')
    membresia, _ = Membresia.objects.get_or_create(tenant=persona.tenant, user=user, role=Membresia.Rol.ESTUDIANTE)
    if not membresia.is_active:
        membresia.is_active = True
        membresia.save(update_fields=['is_active'])
    return clave_nueva(user)


def celular_de(user, tenant):
    persona = next((p for p in user.personas.all() if p.tenant_id == tenant.id), None)
    return (persona.celular if persona else '') or user.phone


def _staff(user, tenant):
    if user is None:
        return None
    return {'nombre': nombre_de(user), 'celular': celular_de(user, tenant)}


def _llamada(llamada, tenant):
    return {
        'id': llamada.id,
        'fecha_hora': llamada.fecha_hora,
        'estado': llamada.estado,
        'estado_nombre': llamada.get_estado_display(),
        'course_name': llamada.inscripcion.course.name,
        'staff': _staff(llamada.staff, tenant),
    }


def _piezas(inscripcion):
    piezas = getattr(inscripcion, 'piezas_avanzado', None)
    if piezas is None:
        return None
    return {campo: getattr(piezas, campo) for campo in PiezasAvanzado.CAMPOS}


def inicio_del_estudiante(tenant, user, ahora=None):
    """Sus entrenamientos con su propio pago, y sus llamadas. Nada de notas ni de datos de otras personas."""
    ahora = ahora or timezone.now()
    persona = Persona.objects.filter(tenant=tenant, user=user).first()
    inscripciones = (
        Enrollment.objects.filter(tenant=tenant, student=user).exclude(status__in=NO_CUENTAN)
        .select_related('course__program', 'staff').prefetch_related('pagos', 'staff__personas')
        .order_by('-course__start_date')
    )
    llamadas = (
        LlamadaSeguimiento.objects.filter(tenant=tenant, inscripcion__student=user)
        .select_related('inscripcion__course', 'staff').prefetch_related('staff__personas')
    )
    proximas = llamadas.filter(estado=LlamadaSeguimiento.Estado.PROGRAMADA, fecha_hora__gte=ahora - timedelta(hours=1))
    recientes = llamadas.filter(fecha_hora__lt=ahora).exclude(estado=LlamadaSeguimiento.Estado.PROGRAMADA)
    return {
        'nombre': nombre_de(user),
        'email': user.email,
        'centro': tenant.name,
        'persona': persona.id if persona else None,
        'inscripciones': [
            {
                'id': i.id,
                'course_name': i.course.name,
                'nivel': i.course.program.nivel,
                'start_date': i.course.start_date,
                'end_date': i.course.end_date,
                'estado_pago': i.estado_pago,
                'valor': i.valor,
                'pagado': i.pagado,
                'saldo': i.saldo,
                'staff': _staff(i.staff, tenant),
                'piezas': _piezas(i),
            }
            for i in inscripciones
        ],
        'proximas_llamadas': [_llamada(l, tenant) for l in proximas.order_by('fecha_hora')],
        'llamadas_recientes': [_llamada(l, tenant) for l in recientes.order_by('-fecha_hora')[:LLAMADAS_RECIENTES]],
    }
