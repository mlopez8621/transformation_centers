"""Mensajes entre el staff y su grupo. Reemplazan el grupo de WhatsApp."""

from django.db.models import Max, Q

from tenants.models import Membresia

from .grupos import NO_CUENTAN, dirige, nombre_de
from .models import Conversacion, Enrollment, LecturaConversacion, Mensaje

Rol = Membresia.Rol
Tipo = Conversacion.Tipo
MENSAJES_POR_PAGINA = 200


def _inscripciones_activas(tenant):
    return Enrollment.objects.filter(tenant=tenant, staff__isnull=False).exclude(status__in=NO_CUENTAN)


def asegurar_conversaciones(user, tenant):
    """Crea las conversaciones que le tocan al usuario según los grupos actuales y las devuelve."""
    inscripciones = _inscripciones_activas(tenant).filter(Q(staff=user) | Q(student=user)).select_related('course')
    ids = set()
    for inscripcion in inscripciones:
        directa, _ = Conversacion.objects.get_or_create(
            tenant=tenant, tipo=Tipo.DIRECTA, staff_id=inscripcion.staff_id, inscripcion=inscripcion,
            defaults={'course': inscripcion.course},
        )
        grupo, _ = Conversacion.objects.get_or_create(
            tenant=tenant, tipo=Tipo.GRUPO, staff_id=inscripcion.staff_id, course=inscripcion.course,
        )
        ids.update({directa.id, grupo.id})
    return Conversacion.objects.filter(pk__in=ids)


def participa(user, conversacion):
    if conversacion.staff_id == user.id:
        return True
    if conversacion.tipo == Tipo.DIRECTA:
        return conversacion.inscripcion is not None and conversacion.inscripcion.student_id == user.id
    return _inscripciones_activas(conversacion.tenant).filter(
        course=conversacion.course, staff=conversacion.staff, student=user,
    ).exists()


def puede_leer(user, conversacion):
    """Los participantes, el administrador del centro y el director de la edición."""
    if participa(user, conversacion) or user.es_superadmin or user.tiene_rol(conversacion.tenant, Rol.ADMIN_CENTRO):
        return True
    return conversacion.course is not None and dirige(user, conversacion.course)


def titulo_para(user, conversacion):
    if conversacion.tipo == Tipo.GRUPO:
        if conversacion.staff_id == user.id:
            return f'Mi grupo · {conversacion.course.name}'
        return f'Grupo de {nombre_de(conversacion.staff)} · {conversacion.course.name}'
    if conversacion.staff_id == user.id:
        return nombre_de(conversacion.inscripcion.student)
    if conversacion.inscripcion.student_id == user.id:
        return nombre_de(conversacion.staff)
    return f'{nombre_de(conversacion.staff)} y {nombre_de(conversacion.inscripcion.student)}'


def resumen(user, conversaciones):
    """Cada conversación con su título, el último mensaje y cuántos no ha leído el usuario."""
    conversaciones = list(
        conversaciones.select_related('course', 'staff', 'inscripcion__student').annotate(ultimo=Max('mensajes__id'))
    )
    leidos = dict(
        LecturaConversacion.objects.filter(user=user, conversacion__in=conversaciones)
        .values_list('conversacion_id', 'ultimo_leido')
    )
    ultimos = {m.id: m for m in Mensaje.objects.filter(pk__in=[c.ultimo for c in conversaciones if c.ultimo]).select_related('autor')}
    filas = []
    for conversacion in conversaciones:
        ultimo = ultimos.get(conversacion.ultimo)
        sin_leer = conversacion.mensajes.filter(id__gt=leidos.get(conversacion.id, 0)).exclude(autor=user).count()
        filas.append({
            'id': conversacion.id,
            'tipo': conversacion.tipo,
            'titulo': titulo_para(user, conversacion),
            'course': conversacion.course_id,
            'course_name': conversacion.course.name,
            'participa': participa(user, conversacion),
            'sin_leer': sin_leer,
            'ultimo_mensaje': None if ultimo is None else datos_mensaje(ultimo, user),
        })
    filas.sort(key=lambda f: (f['ultimo_mensaje'] is None, -(f['ultimo_mensaje'] or {}).get('id', 0), f['titulo']))
    return filas


def datos_mensaje(mensaje, user):
    return {
        'id': mensaje.id,
        'texto': mensaje.texto,
        'autor': mensaje.autor_id,
        'autor_nombre': nombre_de(mensaje.autor) if mensaje.autor else 'Usuario eliminado',
        'propio': mensaje.autor_id == user.id,
        'created_at': mensaje.created_at,
    }


def mensajes_de(conversacion, user, despues=0):
    """Los mensajes nuevos desde `despues` (o los últimos) y marca la conversación como leída."""
    mensajes = conversacion.mensajes.select_related('autor')
    if despues:
        mensajes = list(mensajes.filter(id__gt=despues)[:MENSAJES_POR_PAGINA])
    else:
        mensajes = list(mensajes.order_by('-id')[:MENSAJES_POR_PAGINA])[::-1]
    if mensajes and participa(user, conversacion):
        lectura, _ = LecturaConversacion.objects.get_or_create(conversacion=conversacion, user=user)
        if mensajes[-1].id > lectura.ultimo_leido:
            lectura.ultimo_leido = mensajes[-1].id
            lectura.save(update_fields=['ultimo_leido'])
    return [datos_mensaje(m, user) for m in mensajes]
