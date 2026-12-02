from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers
from tenants.models import Membresia
from .camino import camino_de, inscripciones_de
from .equipo import la_gestiona_el_centro, poner_roles
from .estudiante import clave_nueva, generar_clave
from .grupos import NO_CUENTAN, nombre_de, staff_de_edicion, staff_del_centro
from .models import (
    AspectoRueda, Asistencia, Program, Course, DiaEdicion, Enrollment, Entrenador, EntrenadorEdicion, EquipoPL,
    Fundacion, Legado, LlamadaInvitacion, LlamadaSeguimiento, NotaObservador, Pago, Persona, PiezasAvanzado,
    PuntajeAspecto, RecaudoLegado, Schedule,
)
from .seguimiento import fechas_de_la_serie, hasta_por_defecto


def validar_mismo_centro(serializer, objeto, mensaje):
    """Rechaza referencias a objetos de otro centro distinto al de la petición."""
    centro = serializer.context.get('centro')
    if centro is not None and objeto.tenant_id != centro.id:
        raise serializers.ValidationError(mensaje)
    return objeto


def validar_angel(nombre, celular):
    """El ángel se guarda completo: nombre y celular, o ninguno de los dos."""
    if nombre and not celular:
        raise serializers.ValidationError({'angel_celular': 'Indica el celular del ángel.'})
    if celular and not nombre:
        raise serializers.ValidationError({'angel_nombre': 'Indica el nombre del ángel.'})


def separar_nombre(nombre):
    partes = (nombre or '').split()
    return (partes[0] if partes else ''), ' '.join(partes[1:])


def usuario_por_correo(email, nombre=''):
    """Busca al usuario por correo, sin distinguir mayúsculas, o lo crea sin clave."""
    User = get_user_model()
    user = User.objects.filter(email__iexact=email).first()
    if user is not None:
        return user
    first_name, last_name = separar_nombre(nombre)
    user = User(username=email, email=email, first_name=first_name, last_name=last_name)
    user.set_unusable_password()
    user.save()
    return user


def resumen_inscripcion(inscripcion):
    if inscripcion is None:
        return None
    return {
        'id': inscripcion.id,
        'course': inscripcion.course_id,
        'course_name': inscripcion.course.name,
        'nivel': inscripcion.course.program.nivel,
        'end_date': inscripcion.course.end_date,
        'status': inscripcion.status,
    }


def datos_camino(camino):
    return {
        'etapa': camino.etapa,
        'motivo': camino.motivo,
        'ultima': resumen_inscripcion(camino.ultima),
        'actual': resumen_inscripcion(camino.actual),
        'siguiente_nivel': camino.siguiente_nivel,
        'inscripcion_sin_pago': resumen_inscripcion(camino.inscripcion_sin_pago),
    }


class InscripcionDePersonaSerializer(serializers.ModelSerializer):
    course_name = serializers.CharField(source='course.name', read_only=True)
    nivel = serializers.CharField(source='course.program.nivel', read_only=True)
    start_date = serializers.DateTimeField(source='course.start_date', read_only=True)

    class Meta:
        model = Enrollment
        fields = ['id', 'course', 'course_name', 'nivel', 'start_date', 'status', 'estado_pago', 'enrollment_date']
        read_only_fields = fields


class PersonaSerializer(serializers.ModelSerializer):
    """Ficha de la persona en el centro, con su recorrido de inscripciones."""

    nombre = serializers.CharField(max_length=300, write_only=True)
    email = serializers.EmailField(write_only=True)
    inscripciones = serializers.SerializerMethodField()
    camino = serializers.SerializerMethodField()

    class Meta:
        model = Persona
        fields = [
            'id', 'nombre', 'email', 'celular', 'documento', 'notas',
            'angel_nombre', 'angel_celular', 'inscripciones', 'camino', 'tenant', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'tenant', 'created_at', 'updated_at']
        extra_kwargs = {'celular': {'required': True, 'allow_blank': False}}

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['nombre'] = instance.user.get_full_name() or instance.user.email
        data['email'] = instance.user.email
        return data

    def get_inscripciones(self, obj):
        return InscripcionDePersonaSerializer(inscripciones_de(obj), many=True).data

    def get_camino(self, obj):
        return datos_camino(camino_de(obj))

    def validate_email(self, email):
        if self.instance is not None and email.lower() != self.instance.user.email.lower():
            raise serializers.ValidationError('El correo no se puede cambiar.')
        return email

    def validate(self, attrs):
        validar_angel(
            attrs.get('angel_nombre', getattr(self.instance, 'angel_nombre', '')),
            attrs.get('angel_celular', getattr(self.instance, 'angel_celular', '')),
        )
        if self.instance is None:
            centro = self.context.get('centro')
            if Persona.objects.filter(tenant=centro, user__email__iexact=attrs['email']).exists():
                raise serializers.ValidationError({'email': 'Ya hay una persona con ese correo en este centro.'})
        return attrs

    def create(self, validated_data):
        nombre = validated_data.pop('nombre')
        user = usuario_por_correo(validated_data.pop('email'), nombre)
        return super().create({**validated_data, 'user': user})

    def update(self, instance, validated_data):
        validated_data.pop('email', None)
        nombre = validated_data.pop('nombre', None)
        if nombre is not None:
            instance.user.first_name, instance.user.last_name = separar_nombre(nombre)
            instance.user.save(update_fields=['first_name', 'last_name'])
        return super().update(instance, validated_data)


class ProgramSerializer(serializers.ModelSerializer):
    """Serializer para el modelo Program."""

    class Meta:
        model = Program
        fields = [
            'id', 'name', 'nivel', 'description', 'program_type', 'duration_hours',
            'difficulty_level', 'prerequisites', 'is_active', 'tenant',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'tenant', 'created_at', 'updated_at']


class EntrenadorSerializer(serializers.ModelSerializer):
    """Entrada del directorio de entrenadores."""

    class Meta:
        model = Entrenador
        fields = ['id', 'nombre', 'telefono', 'email', 'notas', 'activo', 'tenant', 'created_at', 'updated_at']
        read_only_fields = ['id', 'tenant', 'created_at', 'updated_at']


class EntrenadorEdicionSerializer(serializers.ModelSerializer):
    """Un periodo en que un entrenador lleva la sala de una edición."""

    entrenador_nombre = serializers.CharField(source='entrenador.nombre', read_only=True)
    entrenador_telefono = serializers.CharField(source='entrenador.telefono', read_only=True)
    asignado_por = serializers.SerializerMethodField()

    class Meta:
        model = EntrenadorEdicion
        fields = ['id', 'entrenador', 'entrenador_nombre', 'entrenador_telefono', 'desde', 'hasta', 'asignado_por']
        read_only_fields = fields

    def get_asignado_por(self, obj):
        return obj.asignado_por.email if obj.asignado_por else None


class AsignarEntrenadorSerializer(serializers.Serializer):
    entrenador = serializers.PrimaryKeyRelatedField(queryset=Entrenador.objects.all())

    def validate_entrenador(self, entrenador):
        validar_mismo_centro(self, entrenador, 'El entrenador no pertenece a este centro.')
        if not entrenador.activo:
            raise serializers.ValidationError('El entrenador está inactivo.')
        return entrenador


class CourseSerializer(serializers.ModelSerializer):
    """Serializer para el modelo Course."""

    nivel = serializers.CharField(source='program.nivel', read_only=True)
    entrenador = serializers.SerializerMethodField()
    director = serializers.PrimaryKeyRelatedField(
        queryset=get_user_model().objects.all(), required=False, allow_null=True,
    )
    director_nombre = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = [
            'id', 'name', 'program', 'nivel', 'tenant', 'start_date', 'end_date',
            'max_students', 'current_students', 'valor', 'status', 'instructor', 'entrenador',
            'director', 'director_nombre', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'tenant', 'current_students', 'created_at', 'updated_at']

    def validate_program(self, program):
        return validar_mismo_centro(self, program, 'El programa no pertenece a este centro.')

    def validate_director(self, director):
        centro = self.context.get('centro')
        if director is None or centro is None:
            return director
        if self.instance is not None and director.pk == self.instance.director_id:
            return director
        if not staff_del_centro(centro, (Membresia.Rol.DIRECTOR,)).filter(pk=director.pk).exists():
            raise serializers.ValidationError('La persona no es director activo de este centro.')
        return director

    def get_entrenador(self, obj):
        vigente = next((p for p in obj.entrenadores.all() if p.hasta is None), None)
        return EntrenadorEdicionSerializer(vigente).data if vigente else None

    def get_director_nombre(self, obj):
        return nombre_de(obj.director) if obj.director else None


class EnrollmentSerializer(serializers.ModelSerializer):
    """Serializer para el modelo Enrollment."""

    student = serializers.PrimaryKeyRelatedField(
        queryset=get_user_model().objects.all(),
        required=False,
        allow_null=True,
    )
    student_name = serializers.SerializerMethodField()
    student_email = serializers.SerializerMethodField()
    persona = serializers.SerializerMethodField()
    new_student_name = serializers.CharField(write_only=True, required=False, allow_blank=True)
    new_student_email = serializers.EmailField(write_only=True, required=False)
    new_student_celular = serializers.CharField(write_only=True, required=False, allow_blank=True, max_length=30)
    angel_nombre = serializers.CharField(write_only=True, required=False, allow_blank=True, max_length=200)
    angel_celular = serializers.CharField(write_only=True, required=False, allow_blank=True, max_length=30)
    valor = serializers.IntegerField(min_value=0, required=False)
    pagado = serializers.IntegerField(read_only=True)
    saldo = serializers.IntegerField(read_only=True)
    puede_ingresar = serializers.BooleanField(read_only=True)

    class Meta:
        model = Enrollment
        fields = [
            'id', 'student', 'student_name', 'student_email', 'persona', 'new_student_name',
            'new_student_email', 'new_student_celular', 'angel_nombre', 'angel_celular',
            'course', 'tenant', 'status', 'enrollment_date', 'grade', 'notes',
            'valor', 'pagado', 'saldo', 'estado_pago', 'puede_ingresar', 'staff',
        ]
        read_only_fields = ['id', 'tenant', 'student_name', 'student_email', 'enrollment_date', 'estado_pago', 'staff']
        # La unicidad estudiante + edición se valida en validate(): el estudiante
        # puede no existir todavía y crearse a partir de new_student_email.
        validators = []

    def get_student_name(self, obj):
        return obj.student.get_full_name() or obj.student.email

    def get_student_email(self, obj):
        return obj.student.email

    def get_persona(self, obj):
        persona = next((p for p in obj.student.personas.all() if p.tenant_id == obj.tenant_id), None)
        if persona is None:
            return None
        return {
            'id': persona.id,
            'celular': persona.celular,
            'angel_nombre': persona.angel_nombre,
            'angel_celular': persona.angel_celular,
        }

    def validate_course(self, course):
        return validar_mismo_centro(self, course, 'La edición no pertenece a este centro.')

    def validate_valor(self, valor):
        if self.instance is None or valor == self.instance.valor:
            return valor
        user = self.context['request'].user
        centro = self.context.get('centro')
        if not (user.es_superadmin or user.tiene_rol(centro, Membresia.Rol.ADMIN_CENTRO)):
            raise serializers.ValidationError('Solo el administrador del centro cambia el valor de una inscripción.')
        if valor < self.instance.pagado:
            raise serializers.ValidationError(f'El valor no puede ser menor a lo ya pagado ({self.instance.pagado}).')
        return valor

    def validate(self, attrs):
        if self.instance is None and not attrs.get('student'):
            email = attrs.get('new_student_email')
            if not email:
                raise serializers.ValidationError({'new_student_email': 'Indica el correo del estudiante.'})
            attrs['student'] = get_user_model().objects.filter(email__iexact=email).first()

        student = attrs.get('student', getattr(self.instance, 'student', None))
        course = attrs.get('course', getattr(self.instance, 'course', None))
        repetida = Enrollment.objects.filter(student=student, course=course)
        if self.instance is not None:
            repetida = repetida.exclude(pk=self.instance.pk)
        if student is not None and repetida.exists():
            raise serializers.ValidationError({'course': 'El estudiante ya está inscrito en esta edición.'})
        validar_angel(attrs.get('angel_nombre'), attrs.get('angel_celular'))
        return attrs

    def create(self, validated_data):
        name = validated_data.pop('new_student_name', '')
        email = validated_data.pop('new_student_email', None)
        celular = validated_data.pop('new_student_celular', '')
        angel = {
            'angel_nombre': validated_data.pop('angel_nombre', ''),
            'angel_celular': validated_data.pop('angel_celular', ''),
        }
        if validated_data.get('student') is None:
            validated_data['student'] = usuario_por_correo(email, name)
        validated_data.setdefault('valor', validated_data['course'].valor)
        enrollment = super().create(validated_data)

        persona = Persona.de(enrollment.tenant, enrollment.student)
        cambios = {'celular': celular} if celular else {}
        if angel['angel_nombre']:
            cambios.update(angel)
        if cambios:
            Persona.objects.filter(pk=persona.pk).update(**cambios)

        if not enrollment.student.is_superuser:
            Membresia.objects.get_or_create(
                tenant=enrollment.tenant,
                user=enrollment.student,
                role=Membresia.Rol.ESTUDIANTE,
            )
        return enrollment

    def update(self, instance, validated_data):
        for campo in ('new_student_name', 'new_student_email', 'new_student_celular', 'angel_nombre', 'angel_celular'):
            validated_data.pop(campo, None)
        enrollment = super().update(instance, validated_data)
        if 'valor' in validated_data:
            enrollment.actualizar_estado_pago()
        return enrollment


class PagoSerializer(serializers.ModelSerializer):
    """Abono registrado por oficina. El valor no puede pasar del saldo de la inscripción."""

    registrado_por = serializers.SerializerMethodField()
    medio_nombre = serializers.CharField(source='get_medio_display', read_only=True)

    class Meta:
        model = Pago
        fields = [
            'id', 'inscripcion', 'fecha', 'medio', 'medio_nombre', 'valor', 'nota',
            'registrado_por', 'tenant', 'created_at',
        ]
        read_only_fields = ['id', 'tenant', 'registrado_por', 'created_at']
        extra_kwargs = {'fecha': {'required': False}}

    def get_registrado_por(self, obj):
        return obj.registrado_por.email if obj.registrado_por else None

    def validate_inscripcion(self, inscripcion):
        return validar_mismo_centro(self, inscripcion, 'La inscripción no pertenece a este centro.')

    def validate_fecha(self, fecha):
        if fecha > timezone.now():
            raise serializers.ValidationError('La fecha del pago no puede ser futura.')
        return fecha

    def create(self, validated_data):
        with transaction.atomic():
            inscripcion = Enrollment.objects.select_for_update().get(pk=validated_data['inscripcion'].pk)
            if validated_data['valor'] > inscripcion.saldo:
                raise serializers.ValidationError(
                    {'valor': f'El pago supera el saldo pendiente ({inscripcion.saldo}).'}
                )
            pago = super().create({**validated_data, 'inscripcion': inscripcion})
            inscripcion.actualizar_estado_pago()
        return pago


class ScheduleSerializer(serializers.ModelSerializer):
    """Serializer para el modelo Schedule."""

    class Meta:
        model = Schedule
        fields = [
            'id', 'course', 'day_of_week', 'start_time', 'end_time',
            'classroom', 'tenant',
        ]
        read_only_fields = ['id', 'tenant']


class LlamadaInvitacionSerializer(serializers.ModelSerializer):
    """Llamada de invitación a un prospecto, con su resultado."""

    resultado_nombre = serializers.CharField(source='get_resultado_display', read_only=True)
    edicion_invitada_nombre = serializers.CharField(source='edicion_invitada.name', read_only=True, default=None)
    registrado_por = serializers.SerializerMethodField()

    class Meta:
        model = LlamadaInvitacion
        fields = [
            'id', 'persona', 'fecha', 'resultado', 'resultado_nombre', 'edicion_invitada',
            'edicion_invitada_nombre', 'nota', 'registrado_por', 'tenant', 'created_at',
        ]
        read_only_fields = ['id', 'tenant', 'registrado_por', 'created_at']
        extra_kwargs = {'fecha': {'required': False}}

    def get_registrado_por(self, obj):
        return obj.registrado_por.email if obj.registrado_por else None

    def validate_persona(self, persona):
        return validar_mismo_centro(self, persona, 'La persona no pertenece a este centro.')

    def validate_edicion_invitada(self, edicion):
        if edicion is None:
            return edicion
        return validar_mismo_centro(self, edicion, 'La edición no pertenece a este centro.')

    def validate_fecha(self, fecha):
        if fecha > timezone.now():
            raise serializers.ValidationError('La fecha de la llamada no puede ser futura.')
        return fecha


def datos_prospecto(persona, camino):
    """Fila de la lista de prospectos. Espera las llamadas precargadas, de la más reciente a la más antigua."""
    llamadas = list(persona.llamadas_invitacion.all())
    ultima_llamada = llamadas[0] if llamadas else None
    return {
        'persona': persona.id,
        'nombre': persona.user.get_full_name() or persona.user.email,
        'email': persona.user.email,
        'celular': persona.celular,
        'angel_nombre': persona.angel_nombre,
        **datos_camino(camino),
        'llamadas': len(llamadas),
        'ultima_llamada': None if ultima_llamada is None else {
            'fecha': ultima_llamada.fecha,
            'resultado': ultima_llamada.resultado,
            'resultado_nombre': ultima_llamada.get_resultado_display(),
        },
    }


class DiaEdicionSerializer(serializers.ModelSerializer):
    course_name = serializers.CharField(source='course.name', read_only=True)

    class Meta:
        model = DiaEdicion
        fields = ['id', 'course', 'course_name', 'numero', 'fecha', 'bloque', 'tenant']
        read_only_fields = fields


class GenerarDiasSerializer(serializers.Serializer):
    """Sin fechas, toma cada día entre el inicio y el fin de la edición (hora de Bogotá)."""

    MAXIMO_SIN_FECHAS = 10

    fechas = serializers.ListField(child=serializers.DateField(), required=False, allow_empty=False, max_length=60)

    def validate(self, attrs):
        edicion = self.context['edicion']
        if attrs.get('fechas'):
            attrs['fechas'] = sorted(set(attrs['fechas']))
            return attrs
        inicio = timezone.localtime(edicion.start_date).date()
        fin = timezone.localtime(edicion.end_date).date()
        total = (fin - inicio).days + 1
        if total > self.MAXIMO_SIN_FECHAS:
            raise serializers.ValidationError({
                'fechas': f'La edición abarca {total} días. Indica las fechas de cada día (por ejemplo, los fines de semana de PL).',
            })
        attrs['fechas'] = [inicio + timedelta(days=i) for i in range(total)]
        return attrs


class MarcarAsistenciaSerializer(serializers.Serializer):
    class Momento:
        OFICINA = 'oficina'
        SALA = 'sala'

    inscripcion = serializers.PrimaryKeyRelatedField(queryset=Enrollment.objects.all())
    momento = serializers.ChoiceField(choices=[Momento.OFICINA, Momento.SALA])
    presente = serializers.BooleanField(default=True)

    def validate(self, attrs):
        dia = self.context['dia']
        inscripcion = attrs['inscripcion']
        if inscripcion.course_id != dia.course_id:
            raise serializers.ValidationError({'inscripcion': 'La inscripción no es de esta edición.'})
        if attrs['presente'] and not inscripcion.puede_ingresar:
            raise serializers.ValidationError({'inscripcion': 'Sin pago ni acuerdo de pago no puede entrar.'})

        asistencia = Asistencia.objects.filter(dia=dia, inscripcion=inscripcion).first()
        oficina = asistencia is not None and asistencia.llego_oficina is not None
        sala = asistencia is not None and asistencia.entro_sala is not None
        if attrs['momento'] == self.Momento.SALA and attrs['presente'] and not oficina:
            raise serializers.ValidationError({'momento': 'Primero marca la llegada a la oficina.'})
        if attrs['momento'] == self.Momento.OFICINA and not attrs['presente'] and sala:
            raise serializers.ValidationError({'momento': 'Primero quita la entrada a la sala.'})
        return attrs

    def registrar(self, user):
        dia = self.context['dia']
        datos = self.validated_data
        asistencia, _ = Asistencia.objects.get_or_create(tenant=dia.tenant, dia=dia, inscripcion=datos['inscripcion'])
        hora = timezone.now() if datos['presente'] else None
        quien = user if datos['presente'] else None
        if datos['momento'] == self.Momento.OFICINA:
            asistencia.llego_oficina, asistencia.oficina_por = hora, quien
        else:
            asistencia.entro_sala, asistencia.sala_por = hora, quien
        asistencia.save()
        return asistencia


class StaffDelCentroField(serializers.PrimaryKeyRelatedField):
    """Staff activo del centro si la edición es del Básico o el Avanzado; senior activo si es del PL."""

    default_error_messages = {
        'does_not_exist': 'La persona no puede acompañar esta edición: el Programa de Liderazgo lo acompaña '
                          'un senior y el Básico y el Avanzado, un staff.',
    }

    def get_queryset(self):
        return staff_de_edicion(self.context['edicion'])


class AsignarStaffSerializer(serializers.Serializer):
    """Pone a las inscripciones indicadas en el grupo de `staff`, o las deja sin staff si es nulo."""

    inscripciones = serializers.ListField(child=serializers.IntegerField(), allow_empty=False, max_length=500)
    staff = StaffDelCentroField(allow_null=True)

    def validate_inscripciones(self, ids):
        edicion = self.context['edicion']
        inscripciones = Enrollment.objects.filter(course=edicion, pk__in=set(ids)).exclude(status__in=NO_CUENTAN)
        if inscripciones.count() != len(set(ids)):
            raise serializers.ValidationError('Hay inscripciones que no son de esta edición o no están activas.')
        return inscripciones

    def asignar(self):
        return self.validated_data['inscripciones'].update(staff=self.validated_data['staff'])


class RepartirStaffSerializer(serializers.Serializer):
    staff = serializers.ListField(child=StaffDelCentroField(), allow_empty=False, max_length=100)

    def validate_staff(self, staff):
        return list({s.id: s for s in staff}.values())


class NotaObservadorSerializer(serializers.ModelSerializer):
    """Nota del observador sobre un estudiante. Lleva fecha y hora, autor y texto."""

    tipo_nombre = serializers.CharField(source='get_tipo_display', read_only=True)
    autor_nombre = serializers.SerializerMethodField()
    course = serializers.IntegerField(source='inscripcion.course_id', read_only=True)
    course_name = serializers.CharField(source='inscripcion.course.name', read_only=True)

    class Meta:
        model = NotaObservador
        fields = [
            'id', 'inscripcion', 'course', 'course_name', 'tipo', 'tipo_nombre', 'texto',
            'autor', 'autor_nombre', 'tenant', 'created_at',
        ]
        read_only_fields = ['id', 'tenant', 'autor', 'created_at']

    def get_autor_nombre(self, obj):
        return nombre_de(obj.autor) if obj.autor else None

    def validate_inscripcion(self, inscripcion):
        return validar_mismo_centro(self, inscripcion, 'La inscripción no pertenece a este centro.')

    def validate_texto(self, texto):
        texto = texto.strip()
        if not texto:
            raise serializers.ValidationError('Escribe la nota.')
        return texto


def validar_staff_del_centro(centro, staff):
    if staff is not None and centro is not None and not staff_del_centro(centro).filter(pk=staff.pk).exists():
        raise serializers.ValidationError('La persona no es staff ni senior activo de este centro.')
    return staff


def validar_futura(fecha_hora):
    if fecha_hora < timezone.now() - timedelta(minutes=5):
        raise serializers.ValidationError('La llamada debe quedar en el futuro.')
    return fecha_hora


def validar_inscripcion_activa(serializer, inscripcion):
    validar_mismo_centro(serializer, inscripcion, 'La inscripción no pertenece a este centro.')
    if inscripcion.status in NO_CUENTAN:
        raise serializers.ValidationError('La inscripción no está activa.')
    return inscripcion


class LlamadaSeguimientoSerializer(serializers.ModelSerializer):
    """Llamada de seguimiento. La fecha solo cambia mientras está programada."""

    Estado = LlamadaSeguimiento.Estado

    staff = serializers.PrimaryKeyRelatedField(queryset=get_user_model().objects.all(), required=False, allow_null=True)
    estado_nombre = serializers.CharField(source='get_estado_display', read_only=True)
    estudiante_nombre = serializers.SerializerMethodField()
    celular = serializers.SerializerMethodField()
    staff_nombre = serializers.SerializerMethodField()
    course = serializers.IntegerField(source='inscripcion.course_id', read_only=True)
    course_name = serializers.CharField(source='inscripcion.course.name', read_only=True)
    reprogramada_en = serializers.SerializerMethodField()

    class Meta:
        model = LlamadaSeguimiento
        fields = [
            'id', 'inscripcion', 'estudiante_nombre', 'celular', 'course', 'course_name', 'staff', 'staff_nombre',
            'fecha_hora', 'estado', 'estado_nombre', 'nota', 'reprogramada_desde', 'reprogramada_en',
            'tenant', 'created_at',
        ]
        read_only_fields = ['id', 'tenant', 'reprogramada_desde', 'created_at']

    def get_estudiante_nombre(self, obj):
        return nombre_de(obj.inscripcion.student)

    def get_celular(self, obj):
        persona = next((p for p in obj.inscripcion.student.personas.all() if p.tenant_id == obj.tenant_id), None)
        return persona.celular if persona else ''

    def get_staff_nombre(self, obj):
        return nombre_de(obj.staff) if obj.staff else None

    def get_reprogramada_en(self, obj):
        siguiente = getattr(obj, 'reprogramacion', None)
        return siguiente.id if siguiente else None

    def validate_inscripcion(self, inscripcion):
        if self.instance is not None and inscripcion != self.instance.inscripcion:
            raise serializers.ValidationError('La llamada no se cambia de estudiante.')
        return validar_inscripcion_activa(self, inscripcion)

    def validate_staff(self, staff):
        return validar_staff_del_centro(self.context.get('centro'), staff)

    def validate(self, attrs):
        llamada = self.instance
        if llamada is None:
            if 'fecha_hora' not in attrs:
                raise serializers.ValidationError({'fecha_hora': 'Indica la fecha y la hora.'})
            validar_futura(attrs['fecha_hora'])
            attrs.setdefault('staff', attrs['inscripcion'].staff)
            attrs.pop('estado', None)
            return attrs
        estado = attrs.get('estado', llamada.estado)
        if 'fecha_hora' in attrs and attrs['fecha_hora'] != llamada.fecha_hora:
            if estado != self.Estado.PROGRAMADA:
                raise serializers.ValidationError({'fecha_hora': 'Solo se mueve una llamada programada. Si no se hizo, reprográmala.'})
            validar_futura(attrs['fecha_hora'])
        if estado != llamada.estado and hasattr(llamada, 'reprogramacion'):
            raise serializers.ValidationError({'estado': 'La llamada ya fue reprogramada; cambia la nueva.'})
        return attrs


class ProgramarSeguimientoSerializer(serializers.Serializer):
    """Agenda la serie de llamadas de un estudiante: por defecto lunes y jueves hasta el siguiente encuentro."""

    inscripcion = serializers.PrimaryKeyRelatedField(queryset=Enrollment.objects.select_related('course__program'))
    hora = serializers.TimeField()
    dias_semana = serializers.ListField(
        child=serializers.IntegerField(min_value=0, max_value=6), allow_empty=False, max_length=7, default=[0, 3],
    )
    desde = serializers.DateField(required=False)
    hasta = serializers.DateField(required=False)
    staff = serializers.PrimaryKeyRelatedField(queryset=get_user_model().objects.all(), required=False, allow_null=True)

    def validate_inscripcion(self, inscripcion):
        return validar_inscripcion_activa(self, inscripcion)

    def validate_staff(self, staff):
        return validar_staff_del_centro(self.context.get('centro'), staff)

    def validate(self, attrs):
        desde = attrs.get('desde') or timezone.localdate() + timedelta(days=1)
        hasta = attrs.get('hasta') or hasta_por_defecto(attrs['inscripcion'], desde)
        if hasta <= desde:
            raise serializers.ValidationError({'hasta': 'Debe ser posterior al primer día.'})
        fechas = [f for f in fechas_de_la_serie(desde, hasta, set(attrs['dias_semana']), attrs['hora']) if f > timezone.now()]
        if not fechas:
            raise serializers.ValidationError({'dias_semana': 'No queda ninguna llamada entre esas fechas.'})
        attrs.update(desde=desde, hasta=hasta, fechas=fechas)
        attrs.setdefault('staff', attrs['inscripcion'].staff)
        return attrs

    def crear(self, user):
        datos = self.validated_data
        inscripcion = datos['inscripcion']
        existentes = set(inscripcion.llamadas_seguimiento.values_list('fecha_hora', flat=True))
        return LlamadaSeguimiento.objects.bulk_create([
            LlamadaSeguimiento(
                tenant=inscripcion.tenant, inscripcion=inscripcion, staff=datos['staff'],
                fecha_hora=fecha, creada_por=user,
            )
            for fecha in datos['fechas'] if fecha not in existentes
        ])


class ReprogramarLlamadaSerializer(serializers.Serializer):
    fecha_hora = serializers.DateTimeField(validators=[validar_futura])
    nota = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        llamada = self.context['llamada']
        if llamada.estado != LlamadaSeguimiento.Estado.NO_REALIZADA:
            raise serializers.ValidationError({'detail': 'Solo se reprograma una llamada que no se realizó.'})
        if hasattr(llamada, 'reprogramacion'):
            raise serializers.ValidationError({'detail': 'Esta llamada ya fue reprogramada.'})
        return attrs

    def crear(self, user):
        llamada = self.context['llamada']
        return LlamadaSeguimiento.objects.create(
            tenant=llamada.tenant, inscripcion=llamada.inscripcion, staff=llamada.staff,
            fecha_hora=self.validated_data['fecha_hora'], nota=self.validated_data.get('nota', ''),
            reprogramada_desde=llamada, creada_por=user,
        )


class AspectoRuedaSerializer(serializers.ModelSerializer):
    class Meta:
        model = AspectoRueda
        fields = ['id', 'nombre', 'orden', 'activo', 'tenant']
        read_only_fields = ['id', 'tenant']

    def validate_nombre(self, nombre):
        nombre = nombre.strip()
        centro = self.context.get('centro')
        repetido = AspectoRueda.objects.filter(tenant=centro, nombre__iexact=nombre)
        if self.instance is not None:
            repetido = repetido.exclude(pk=self.instance.pk)
        if repetido.exists():
            raise serializers.ValidationError('Ya hay un aspecto con ese nombre.')
        return nombre


class _AspectosDeLaPersona(serializers.Serializer):
    """Valida que los aspectos sean los activos del centro de la persona del contexto."""

    def aspectos_activos(self):
        return {a.id: a for a in AspectoRueda.del_centro(self.context['persona'].tenant)}

    def por_aspecto(self, items, campo, exigir_todos):
        activos = self.aspectos_activos()
        resultado = {}
        for item in items:
            aspecto = activos.get(item['aspecto'])
            if aspecto is None:
                raise serializers.ValidationError(f'El aspecto {item["aspecto"]} no está activo en este centro.')
            if aspecto in resultado:
                raise serializers.ValidationError(f'El aspecto «{aspecto.nombre}» está repetido.')
            resultado[aspecto] = item[campo]
        if exigir_todos and len(resultado) != len(activos):
            faltan = [a.nombre for a in activos.values() if a not in resultado]
            raise serializers.ValidationError(f'Falta puntuar: {", ".join(faltan)}.')
        return resultado


class DeclaracionItemSerializer(serializers.Serializer):
    aspecto = serializers.IntegerField()
    texto = serializers.CharField(allow_blank=True, max_length=2000, trim_whitespace=True)


class PuntajeItemSerializer(serializers.Serializer):
    aspecto = serializers.IntegerField()
    valor = serializers.IntegerField(min_value=0, max_value=PuntajeAspecto.PUNTAJE_MAXIMO)


class CartaDeLogrosSerializer(_AspectosDeLaPersona):
    declaraciones = DeclaracionItemSerializer(many=True, allow_empty=False)

    def validate_declaraciones(self, items):
        return self.por_aspecto(items, 'texto', exigir_todos=False)


class EvaluacionRuedaSerializer(_AspectosDeLaPersona):
    puntajes = PuntajeItemSerializer(many=True, allow_empty=False)

    def validate_puntajes(self, items):
        return self.por_aspecto(items, 'valor', exigir_todos=True)


class PiezasAvanzadoSerializer(serializers.ModelSerializer):
    """Piezas del Avanzado. Crear sobre una inscripción que ya las tiene las actualiza."""

    estudiante_nombre = serializers.CharField(source='inscripcion.student.get_full_name', read_only=True)
    course_name = serializers.CharField(source='inscripcion.course.name', read_only=True)
    actualizado_por_nombre = serializers.SerializerMethodField()

    class Meta:
        model = PiezasAvanzado
        fields = [
            'id', 'inscripcion', 'estudiante_nombre', 'course_name', *PiezasAvanzado.CAMPOS,
            'actualizado_por', 'actualizado_por_nombre', 'updated_at', 'tenant',
        ]
        read_only_fields = ['id', 'actualizado_por', 'updated_at', 'tenant']
        extra_kwargs = {'inscripcion': {'validators': []}}

    def get_actualizado_por_nombre(self, obj):
        return nombre_de(obj.actualizado_por) if obj.actualizado_por else None

    def validate_inscripcion(self, inscripcion):
        if self.instance is not None and inscripcion != self.instance.inscripcion:
            raise serializers.ValidationError('Las piezas no se cambian de inscripción.')
        validar_inscripcion_activa(self, inscripcion)
        if inscripcion.course.program.nivel != Program.Nivel.AVANZADO:
            raise serializers.ValidationError('Las piezas son solo del Avanzado.')
        return inscripcion

    def create(self, validated_data):
        inscripcion = validated_data.pop('inscripcion')
        piezas, _ = PiezasAvanzado.objects.update_or_create(inscripcion=inscripcion, defaults=validated_data)
        return piezas


class FundacionSerializer(serializers.ModelSerializer):
    total_recaudado = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Fundacion
        fields = [
            'id', 'nombre', 'descripcion', 'contacto_nombre', 'contacto_celular', 'activa', 'total_recaudado', 'tenant',
        ]
        read_only_fields = ['id', 'tenant']
        validators = []

    def validate_nombre(self, nombre):
        nombre = nombre.strip()
        otras = Fundacion.objects.filter(tenant=self.context.get('centro'), nombre__iexact=nombre)
        if self.instance is not None:
            otras = otras.exclude(pk=self.instance.pk)
        if otras.exists():
            raise serializers.ValidationError('Ya hay una fundación con ese nombre.')
        return nombre


class IntegranteEquipoSerializer(serializers.ModelSerializer):
    nombre = serializers.SerializerMethodField()

    class Meta:
        model = Enrollment
        fields = ['id', 'nombre']

    def get_nombre(self, obj):
        return nombre_de(obj.student)


class EquipoPLSerializer(serializers.ModelSerializer):
    """Equipo de una edición del PL. Una inscripción está a lo sumo en un equipo de su edición."""

    course_name = serializers.CharField(source='course.name', read_only=True)
    integrantes = serializers.PrimaryKeyRelatedField(
        queryset=Enrollment.objects.all(), many=True, required=False, write_only=True,
    )
    integrantes_detalle = IntegranteEquipoSerializer(source='integrantes', many=True, read_only=True)
    total_recaudado = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = EquipoPL
        fields = [
            'id', 'course', 'course_name', 'nombre', 'integrantes', 'integrantes_detalle', 'total_recaudado', 'tenant',
        ]
        read_only_fields = ['id', 'tenant']
        validators = []

    def validate_course(self, course):
        if self.instance is not None and course != self.instance.course:
            raise serializers.ValidationError('El equipo no se cambia de edición.')
        validar_mismo_centro(self, course, 'La edición no pertenece a este centro.')
        if course.program.nivel != Program.Nivel.PL:
            raise serializers.ValidationError('Los equipos son solo del Programa de Liderazgo.')
        return course

    def validate(self, attrs):
        course = attrs.get('course') or self.instance.course
        nombre = attrs.get('nombre', self.instance.nombre if self.instance else '').strip()
        if 'nombre' in attrs:
            attrs['nombre'] = nombre
        otros = EquipoPL.objects.filter(course=course, nombre__iexact=nombre)
        if self.instance is not None:
            otros = otros.exclude(pk=self.instance.pk)
        if otros.exists():
            raise serializers.ValidationError({'nombre': 'Ya hay un equipo con ese nombre en esta edición.'})

        integrantes = attrs.get('integrantes')
        if integrantes is not None:
            for inscripcion in integrantes:
                if inscripcion.course_id != course.id:
                    raise serializers.ValidationError({'integrantes': 'Todos los integrantes deben ser de esta edición.'})
                if inscripcion.status in NO_CUENTAN:
                    raise serializers.ValidationError({'integrantes': f'{nombre_de(inscripcion.student)} no está activo.'})
            en_otro = Enrollment.objects.filter(pk__in=[i.pk for i in integrantes], equipos_pl__course=course)
            if self.instance is not None:
                en_otro = en_otro.exclude(equipos_pl=self.instance)
            en_otro = list(en_otro.select_related('student'))
            if en_otro:
                raise serializers.ValidationError(
                    {'integrantes': f'{nombre_de(en_otro[0].student)} ya está en otro equipo de esta edición.'}
                )
        return attrs


class LegadoSerializer(serializers.ModelSerializer):
    equipo_nombre = serializers.CharField(source='equipo.nombre', read_only=True)
    course = serializers.IntegerField(source='equipo.course_id', read_only=True)
    course_name = serializers.CharField(source='equipo.course.name', read_only=True)
    fundacion_nombre = serializers.CharField(source='fundacion.nombre', read_only=True)
    total_recaudado = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Legado
        fields = [
            'id', 'equipo', 'equipo_nombre', 'course', 'course_name', 'nombre', 'fundacion', 'fundacion_nombre',
            'descripcion', 'total_recaudado', 'tenant', 'created_at',
        ]
        read_only_fields = ['id', 'tenant', 'created_at']

    def validate_equipo(self, equipo):
        if self.instance is not None and equipo != self.instance.equipo:
            raise serializers.ValidationError('El legado no se cambia de equipo.')
        return validar_mismo_centro(self, equipo, 'El equipo no pertenece a este centro.')

    def validate_fundacion(self, fundacion):
        validar_mismo_centro(self, fundacion, 'La fundación no pertenece a este centro.')
        if not fundacion.activa and (self.instance is None or self.instance.fundacion_id != fundacion.id):
            raise serializers.ValidationError('La fundación está inactiva.')
        return fundacion


class RecaudoLegadoSerializer(serializers.ModelSerializer):
    """Inspiración o enrolamiento: lo recolectado en donaciones para un legado, en una fecha."""

    registrado_por_nombre = serializers.SerializerMethodField()

    class Meta:
        model = RecaudoLegado
        fields = ['id', 'legado', 'fecha', 'valor', 'nota', 'registrado_por', 'registrado_por_nombre', 'tenant', 'created_at']
        read_only_fields = ['id', 'registrado_por', 'tenant', 'created_at']
        extra_kwargs = {'fecha': {'required': False}}

    def get_registrado_por_nombre(self, obj):
        return nombre_de(obj.registrado_por) if obj.registrado_por else None

    def validate_legado(self, legado):
        if self.instance is not None and legado != self.instance.legado:
            raise serializers.ValidationError('El recaudo no se cambia de legado.')
        return validar_mismo_centro(self, legado, 'El legado no pertenece a este centro.')

    def validate_fecha(self, fecha):
        if fecha > timezone.localdate():
            raise serializers.ValidationError('La fecha del recaudo no puede estar en el futuro.')
        return fecha


class MiembroSerializer(serializers.ModelSerializer):
    """Persona del equipo del centro y sus roles activos de oficina, staff o senior.

    Al crearla con un correo que ya tiene cuenta, solo se le agregan los roles: su clave no cambia,
    salvo que nunca haya tenido una y la cuenta sea solo de este centro.
    """

    email = serializers.EmailField()
    celular = serializers.CharField(source='phone', required=False, allow_blank=True, max_length=20)
    roles = serializers.ListField(
        child=serializers.ChoiceField(choices=[(r.value, r.label) for r in Membresia.ROLES_DEL_EQUIPO]),
        required=False, write_only=True, max_length=len(Membresia.ROLES_DEL_EQUIPO),
    )
    es_admin = serializers.SerializerMethodField()
    puede_cambiar_clave = serializers.SerializerMethodField()

    class Meta:
        model = get_user_model()
        fields = ['id', 'first_name', 'last_name', 'email', 'celular', 'roles', 'es_admin', 'puede_cambiar_clave']
        extra_kwargs = {'first_name': {'required': True, 'allow_blank': False}}

    def membresias_aqui(self, user):
        return [m for m in user.membresias.all() if m.tenant_id == self.context['centro'].id and m.is_active]

    def to_representation(self, user):
        datos = super().to_representation(user)
        activos = {m.role for m in self.membresias_aqui(user)}
        datos['roles'] = [rol for rol in Membresia.ROLES_DEL_EQUIPO if rol in activos]
        return datos

    def get_es_admin(self, user):
        return any(m.role == Membresia.Rol.ADMIN_CENTRO for m in self.membresias_aqui(user))

    def get_puede_cambiar_clave(self, user):
        return la_gestiona_el_centro(user, self.context['centro'])

    def validate_email(self, email):
        if self.instance is not None and email.lower() != self.instance.email.lower():
            raise serializers.ValidationError('El correo no se cambia: es con el que la persona entra.')
        return email

    def validate_roles(self, roles):
        return list(dict.fromkeys(roles))

    def validate(self, attrs):
        centro = self.context['centro']
        if self.instance is not None:
            cambios = [campo for campo in ('first_name', 'last_name', 'phone') if campo in attrs and attrs[campo] != getattr(self.instance, campo)]
            if cambios and not la_gestiona_el_centro(self.instance, centro):
                raise serializers.ValidationError(
                    {'detail': 'Esta cuenta también se usa fuera de este centro o lo administra; sus datos los cambia la persona.'}
                )
            return attrs
        if not attrs.get('roles'):
            raise serializers.ValidationError({'roles': 'Elige al menos un rol: oficina, staff o senior.'})
        existente = get_user_model().objects.filter(email__iexact=attrs['email']).first()
        if existente is not None:
            if existente.is_superuser:
                raise serializers.ValidationError({'email': 'Ese correo es de un administrador de la plataforma.'})
            if existente.membresias.filter(tenant=centro, role__in=Membresia.ROLES_DEL_EQUIPO, is_active=True).exists():
                raise serializers.ValidationError({'email': 'Esta persona ya está en el equipo; cambia sus roles en la lista.'})
        attrs['existente'] = existente
        return attrs

    def create(self, validated_data):
        centro = self.context['centro']
        roles = validated_data.pop('roles')
        user = validated_data.pop('existente')
        self.clave = None
        with transaction.atomic():
            if user is None:
                user = get_user_model()(username=validated_data['email'], **validated_data)
                self.clave = generar_clave()
                user.set_password(self.clave)
                user.save()
            elif not user.has_usable_password() and la_gestiona_el_centro(user, centro):
                self.clave = clave_nueva(user)
            poner_roles(user, centro, roles)
        return user

    def update(self, instance, validated_data):
        roles = validated_data.pop('roles', None)
        validated_data.pop('email', None)
        with transaction.atomic():
            user = super().update(instance, validated_data)
            if roles is not None:
                poner_roles(user, self.context['centro'], roles)
        return user