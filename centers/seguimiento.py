"""Llamadas de seguimiento: unas dos por semana hasta el siguiente encuentro."""

from datetime import datetime, timedelta

from django.utils import timezone

from .camino import SIGUIENTE_NIVEL
from .models import Course

SEMANAS_SIN_ENCUENTRO = 4
MAXIMO_DE_LLAMADAS = 30


def siguiente_encuentro(inscripcion, hoy=None):
    """Fecha del próximo encuentro: el próximo día de la misma edición (fines de semana de PL)
    o el inicio de la siguiente edición del nivel que sigue. None si no hay ninguno agendado.
    """
    hoy = hoy or timezone.localdate()
    edicion = inscripcion.course
    proximo_dia = edicion.dias.filter(fecha__gt=hoy).order_by('fecha').first()
    if proximo_dia is not None:
        return proximo_dia.fecha
    nivel = SIGUIENTE_NIVEL.get(edicion.program.nivel)
    if nivel is None:
        return None
    siguiente = (
        Course.objects.filter(tenant=edicion.tenant, program__nivel=nivel, start_date__gt=max(edicion.end_date, timezone.now()))
        .exclude(status='cancelled').order_by('start_date').first()
    )
    return timezone.localtime(siguiente.start_date).date() if siguiente else None


def fechas_de_la_serie(desde, hasta, dias_semana, hora):
    """Una llamada a `hora` en cada día de `dias_semana` (0 = lunes) desde `desde` hasta antes de `hasta`."""
    zona = timezone.get_current_timezone()
    fechas = []
    dia = desde
    while dia < hasta and len(fechas) < MAXIMO_DE_LLAMADAS:
        if dia.weekday() in dias_semana:
            fechas.append(timezone.make_aware(datetime.combine(dia, hora), zona))
        dia += timedelta(days=1)
    return fechas


def hasta_por_defecto(inscripcion, desde):
    encuentro = siguiente_encuentro(inscripcion, desde - timedelta(days=1))
    return encuentro or desde + timedelta(weeks=SEMANAS_SIN_ENCUENTRO)
