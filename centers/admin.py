from django.contrib import admin
from .models import (
    AspectoRueda, Asistencia, Conversacion, EvaluacionRueda, Mensaje, TransformationCenter, Program, Course, DiaEdicion, Enrollment, Entrenador, EntrenadorEdicion,
    LlamadaInvitacion, LlamadaSeguimiento, NotaObservador, Pago, Persona, PiezasAvanzado, Schedule,
    EquipoPL, Fundacion, Legado, RecaudoLegado,
)


@admin.register(TransformationCenter)
class TransformationCenterAdmin(admin.ModelAdmin):
    list_display = ('name', 'city', 'manager', 'capacity', 'is_active', 'created_at')
    list_filter = ('is_active', 'city', 'created_at')
    search_fields = ('name', 'city', 'manager__first_name', 'manager__last_name')
    ordering = ('name',)
    raw_id_fields = ('manager',)


@admin.register(Program)
class ProgramAdmin(admin.ModelAdmin):
    list_display = ('name', 'tenant', 'nivel', 'program_type', 'duration_hours', 'difficulty_level', 'is_active')
    list_filter = ('tenant', 'nivel', 'program_type', 'is_active', 'created_at')
    search_fields = ('name', 'description')
    ordering = ('name',)


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('name', 'tenant', 'program', 'start_date', 'valor', 'status', 'current_students', 'max_students')
    list_filter = ('tenant', 'status', 'start_date', 'program__nivel')
    search_fields = ('name', 'program__name', 'tenant__name', 'instructor__first_name', 'instructor__last_name')
    ordering = ('-start_date',)
    raw_id_fields = ('instructor', 'director')
    date_hierarchy = 'start_date'


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ('student', 'course', 'status', 'valor', 'estado_pago', 'staff', 'enrollment_date')
    list_filter = ('tenant', 'status', 'estado_pago', 'enrollment_date', 'course__program__nivel')
    readonly_fields = ('estado_pago',)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        obj.actualizar_estado_pago()
    search_fields = ('student__first_name', 'student__last_name', 'course__name')
    ordering = ('-enrollment_date',)
    raw_id_fields = ('student', 'course', 'staff')


@admin.register(Schedule)
class ScheduleAdmin(admin.ModelAdmin):
    list_display = ('course', 'day_of_week', 'start_time', 'end_time', 'classroom')
    list_filter = ('day_of_week', 'tenant')
    search_fields = ('course__name', 'classroom')
    ordering = ('day_of_week', 'start_time')


@admin.register(Entrenador)
class EntrenadorAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'tenant', 'telefono', 'email', 'activo')
    list_filter = ('tenant', 'activo')
    search_fields = ('nombre', 'telefono', 'email')


@admin.register(EntrenadorEdicion)
class EntrenadorEdicionAdmin(admin.ModelAdmin):
    list_display = ('course', 'entrenador', 'desde', 'hasta', 'asignado_por')
    list_filter = ('tenant', 'hasta')
    search_fields = ('course__name', 'entrenador__nombre')
    raw_id_fields = ('course', 'entrenador', 'asignado_por')


@admin.register(Persona)
class PersonaAdmin(admin.ModelAdmin):
    list_display = ('user', 'tenant', 'celular', 'angel_nombre', 'angel_celular')
    list_filter = ('tenant',)
    search_fields = ('user__first_name', 'user__last_name', 'user__email', 'celular', 'angel_nombre')
    raw_id_fields = ('user',)


@admin.register(Pago)
class PagoAdmin(admin.ModelAdmin):
    """Solo consulta: los pagos se registran desde la aplicación para recalcular el estado de la inscripción."""

    list_display = ('inscripcion', 'fecha', 'medio', 'valor', 'registrado_por')
    list_filter = ('tenant', 'medio', 'fecha')
    search_fields = ('inscripcion__student__email', 'inscripcion__course__name', 'nota')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(LlamadaInvitacion)
class LlamadaInvitacionAdmin(admin.ModelAdmin):
    list_display = ('persona', 'fecha', 'resultado', 'edicion_invitada', 'registrado_por')
    list_filter = ('tenant', 'resultado', 'fecha')
    search_fields = ('persona__user__first_name', 'persona__user__last_name', 'persona__celular', 'nota')
    raw_id_fields = ('persona', 'edicion_invitada', 'registrado_por')


@admin.register(DiaEdicion)
class DiaEdicionAdmin(admin.ModelAdmin):
    list_display = ('course', 'numero', 'fecha', 'bloque')
    list_filter = ('tenant', 'fecha')
    search_fields = ('course__name',)


@admin.register(Asistencia)
class AsistenciaAdmin(admin.ModelAdmin):
    list_display = ('inscripcion', 'dia', 'llego_oficina', 'entro_sala')
    list_filter = ('tenant', 'dia__fecha')
    search_fields = ('inscripcion__student__email', 'inscripcion__course__name')
    raw_id_fields = ('dia', 'inscripcion', 'oficina_por', 'sala_por')


@admin.register(NotaObservador)
class NotaObservadorAdmin(admin.ModelAdmin):
    list_display = ('inscripcion', 'tipo', 'autor', 'created_at')
    list_filter = ('tenant', 'tipo', 'created_at')
    search_fields = ('inscripcion__student__email', 'inscripcion__course__name', 'texto')
    raw_id_fields = ('inscripcion', 'autor')


@admin.register(LlamadaSeguimiento)
class LlamadaSeguimientoAdmin(admin.ModelAdmin):
    list_display = ('inscripcion', 'staff', 'fecha_hora', 'estado')
    list_filter = ('tenant', 'estado', 'fecha_hora')
    search_fields = ('inscripcion__student__email', 'inscripcion__course__name')
    raw_id_fields = ('inscripcion', 'staff', 'reprogramada_desde', 'creada_por')


@admin.register(AspectoRueda)
class AspectoRuedaAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'tenant', 'orden', 'activo')
    list_filter = ('tenant', 'activo')


@admin.register(EvaluacionRueda)
class EvaluacionRuedaAdmin(admin.ModelAdmin):
    list_display = ('persona', 'fecha', 'registrada_por')
    list_filter = ('tenant', 'fecha')
    raw_id_fields = ('persona', 'registrada_por')


@admin.register(Conversacion)
class ConversacionAdmin(admin.ModelAdmin):
    list_display = ('tipo', 'staff', 'course', 'inscripcion', 'created_at')
    list_filter = ('tenant', 'tipo')
    raw_id_fields = ('staff', 'course', 'inscripcion')


@admin.register(Mensaje)
class MensajeAdmin(admin.ModelAdmin):
    list_display = ('conversacion', 'autor', 'created_at')
    list_filter = ('tenant', 'created_at')
    search_fields = ('texto',)
    raw_id_fields = ('conversacion', 'autor')


@admin.register(PiezasAvanzado)
class PiezasAvanzadoAdmin(admin.ModelAdmin):
    list_display = ('inscripcion', 'actualizado_por', 'updated_at')
    list_filter = ('tenant',)
    raw_id_fields = ('inscripcion', 'actualizado_por')


@admin.register(Fundacion)
class FundacionAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'contacto_nombre', 'contacto_celular', 'activa')
    list_filter = ('tenant', 'activa')
    search_fields = ('nombre',)


@admin.register(EquipoPL)
class EquipoPLAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'course')
    list_filter = ('tenant',)
    search_fields = ('nombre',)
    raw_id_fields = ('course', 'integrantes')


@admin.register(Legado)
class LegadoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'equipo', 'fundacion')
    list_filter = ('tenant', 'fundacion')
    search_fields = ('nombre',)
    raw_id_fields = ('equipo',)


@admin.register(RecaudoLegado)
class RecaudoLegadoAdmin(admin.ModelAdmin):
    list_display = ('legado', 'fecha', 'valor', 'registrado_por')
    list_filter = ('tenant', 'fecha')
    raw_id_fields = ('legado', 'registrado_por')
