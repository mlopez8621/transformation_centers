"""Dónde está una persona en el camino Básico → Avanzado → Programa de Liderazgo."""

from dataclasses import dataclass
from typing import Optional

from django.utils import timezone

from .asistencia import asistencia_de
from .models import Enrollment, Program

Nivel = Program.Nivel

SIGUIENTE_NIVEL = {
    Nivel.BASICO: Nivel.AVANZADO,
    Nivel.AVANZADO: Nivel.PL,
}

NO_CUENTAN = ('dropped', 'rejected')


class Etapa:
    ESTUDIANTE = 'ESTUDIANTE'
    PROSPECTO = 'PROSPECTO'
    EGRESADO = 'EGRESADO'


class Motivo:
    SIN_INSCRIPCION = 'SIN_INSCRIPCION'
    NO_CONTINUO = 'NO_CONTINUO'
    NO_SIGUIENTE = 'NO_SIGUIENTE'
    SIN_PAGO = 'SIN_PAGO'


@dataclass
class Camino:
    etapa: str
    motivo: Optional[str] = None
    ultima: Optional[Enrollment] = None
    siguiente_nivel: Optional[str] = None
    inscripcion_sin_pago: Optional[Enrollment] = None
    actual: Optional[Enrollment] = None


def inscripciones_de(persona):
    """Inscripciones de la persona en su centro, en orden de inicio. Usa lo precargado si existe."""
    propias = [e for e in persona.user.enrollments.all() if e.tenant_id == persona.tenant_id]
    return sorted(propias, key=lambda e: e.course.start_date)


def camino_de(persona, ahora=None):
    """Estudiante: tiene una edición sin terminar y puede entrar a la sala (pago completo o acuerdo).
    Egresado: terminó el Programa de Liderazgo. Prospecto: todos los demás, con el motivo.

    No continuó: se marcó así, o la edición ya terminó y faltó a algún día.
    """
    ahora = ahora or timezone.now()
    inscripciones = inscripciones_de(persona)

    vigentes = [e for e in inscripciones if e.course.end_date >= ahora and e.status not in NO_CUENTAN]
    actual = next((e for e in vigentes if e.puede_ingresar), None)
    if actual is not None:
        return Camino(etapa=Etapa.ESTUDIANTE, actual=actual)

    empezadas = [e for e in inscripciones if e.course.start_date <= ahora]
    ultima = empezadas[-1] if empezadas else None
    sin_pago = next((e for e in vigentes if not e.puede_ingresar), None)
    abandono = ultima is not None and (
        ultima.status in NO_CUENTAN
        or (ultima.course.end_date < ahora and not asistencia_de(ultima, timezone.localdate(ahora)).completa)
    )

    if ultima is not None and not abandono and ultima.course.program.nivel == Nivel.PL and sin_pago is None:
        return Camino(etapa=Etapa.EGRESADO, ultima=ultima)

    if ultima is None:
        motivo = Motivo.SIN_PAGO if sin_pago else Motivo.SIN_INSCRIPCION
        siguiente = sin_pago.course.program.nivel if sin_pago else Nivel.BASICO
    elif ultima == sin_pago:
        motivo = Motivo.SIN_PAGO
        siguiente = ultima.course.program.nivel
    elif abandono:
        motivo = Motivo.NO_CONTINUO
        siguiente = ultima.course.program.nivel
    else:
        motivo = Motivo.NO_SIGUIENTE
        siguiente = SIGUIENTE_NIVEL.get(ultima.course.program.nivel)

    return Camino(
        etapa=Etapa.PROSPECTO,
        motivo=motivo,
        ultima=ultima,
        siguiente_nivel=siguiente,
        inscripcion_sin_pago=sin_pago,
    )
