"""Rueda de la vida: declaraciones por aspecto (carta de logros) y puntajes fechados (la cometa)."""

from django.db import transaction

from tenants.models import Membresia

from .grupos import ediciones_que_dirige
from .models import AspectoRueda, DeclaracionAspecto, EvaluacionRueda, PuntajeAspecto

Rol = Membresia.Rol


def puede_acompanar(user, persona):
    """El administrador; el staff o senior que tiene a la persona en su grupo en alguna edición,
    o el director de una edición en la que está inscrita."""
    if user.es_superadmin or user.tiene_rol(persona.tenant, Rol.ADMIN_CENTRO):
        return True
    inscripciones = persona.user.enrollments.filter(tenant=persona.tenant)
    if user.tiene_rol(persona.tenant, *Membresia.ACOMPANANTES) and inscripciones.filter(staff=user).exists():
        return True
    return inscripciones.filter(course__in=ediciones_que_dirige(user, persona.tenant)).exists()


def es_la_persona(user, persona):
    return persona.user_id == user.id and user.tiene_rol(persona.tenant, Rol.ESTUDIANTE)


def _aspecto(aspecto):
    return {'id': aspecto.id, 'nombre': aspecto.nombre, 'orden': aspecto.orden}


def datos_rueda(persona):
    aspectos = list(AspectoRueda.del_centro(persona.tenant))
    declaraciones = {d.aspecto_id: d for d in persona.declaraciones.all()}
    evaluaciones = persona.evaluaciones_rueda.prefetch_related('puntajes').select_related('registrada_por')
    return {
        'persona': persona.id,
        'nombre': persona.user.get_full_name() or persona.user.email,
        'aspectos': [_aspecto(a) for a in aspectos],
        'carta': [
            {
                'aspecto': a.id,
                'texto': declaraciones[a.id].texto if a.id in declaraciones else '',
                'updated_at': declaraciones[a.id].updated_at if a.id in declaraciones else None,
            }
            for a in aspectos
        ],
        'evaluaciones': [
            {
                'id': e.id,
                'fecha': e.fecha,
                'puntajes': {p.aspecto_id: p.valor for p in e.puntajes.all()},
            }
            for e in evaluaciones
        ],
        'puntaje_maximo': PuntajeAspecto.PUNTAJE_MAXIMO,
    }


def guardar_carta(persona, declaraciones):
    """`declaraciones` es {aspecto: texto}. Un texto vacío borra la declaración de ese aspecto."""
    with transaction.atomic():
        for aspecto, texto in declaraciones.items():
            if texto:
                DeclaracionAspecto.objects.update_or_create(
                    persona=persona, aspecto=aspecto, defaults={'texto': texto, 'tenant': persona.tenant},
                )
            else:
                DeclaracionAspecto.objects.filter(persona=persona, aspecto=aspecto).delete()


def registrar_evaluacion(persona, puntajes, user):
    """`puntajes` es {aspecto: valor} con todos los aspectos activos del centro."""
    with transaction.atomic():
        evaluacion = EvaluacionRueda.objects.create(tenant=persona.tenant, persona=persona, registrada_por=user)
        PuntajeAspecto.objects.bulk_create([
            PuntajeAspecto(evaluacion=evaluacion, aspecto=aspecto, valor=valor) for aspecto, valor in puntajes.items()
        ])
    return evaluacion
