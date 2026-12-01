from django.contrib.auth import get_user_model
from rest_framework import serializers
from tenants.models import Membresia
from .models import Program, Course, DirectorEdicion, Enrollment, Entrenador, Schedule


def validar_mismo_centro(serializer, objeto, mensaje):
    """Rechaza referencias a objetos de otro centro distinto al de la petición."""
    centro = serializer.context.get('centro')
    if centro is not None and objeto.tenant_id != centro.id:
        raise serializers.ValidationError(mensaje)
    return objeto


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


class DirectorEdicionSerializer(serializers.ModelSerializer):
    """Un periodo de dirección de una edición."""

    entrenador_nombre = serializers.CharField(source='entrenador.nombre', read_only=True)
    entrenador_telefono = serializers.CharField(source='entrenador.telefono', read_only=True)
    asignado_por = serializers.SerializerMethodField()

    class Meta:
        model = DirectorEdicion
        fields = ['id', 'entrenador', 'entrenador_nombre', 'entrenador_telefono', 'desde', 'hasta', 'asignado_por']
        read_only_fields = fields

    def get_asignado_por(self, obj):
        return obj.asignado_por.email if obj.asignado_por else None


class AsignarDirectorSerializer(serializers.Serializer):
    entrenador = serializers.PrimaryKeyRelatedField(queryset=Entrenador.objects.all())

    def validate_entrenador(self, entrenador):
        validar_mismo_centro(self, entrenador, 'El entrenador no pertenece a este centro.')
        if not entrenador.activo:
            raise serializers.ValidationError('El entrenador está inactivo.')
        return entrenador


class CourseSerializer(serializers.ModelSerializer):
    """Serializer para el modelo Course."""

    nivel = serializers.CharField(source='program.nivel', read_only=True)
    director = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = [
            'id', 'name', 'program', 'nivel', 'tenant', 'start_date', 'end_date',
            'max_students', 'current_students', 'status', 'instructor', 'director',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'tenant', 'current_students', 'created_at', 'updated_at']

    def validate_program(self, program):
        return validar_mismo_centro(self, program, 'El programa no pertenece a este centro.')

    def get_director(self, obj):
        vigente = next((d for d in obj.directores.all() if d.hasta is None), None)
        return DirectorEdicionSerializer(vigente).data if vigente else None


class EnrollmentSerializer(serializers.ModelSerializer):
    """Serializer para el modelo Enrollment."""

    student = serializers.PrimaryKeyRelatedField(
        queryset=get_user_model().objects.all(),
        required=False,
        allow_null=True,
    )
    student_name = serializers.SerializerMethodField()
    student_email = serializers.SerializerMethodField()
    new_student_name = serializers.CharField(write_only=True, required=False, allow_blank=True)
    new_student_email = serializers.EmailField(write_only=True, required=False)

    class Meta:
        model = Enrollment
        fields = [
            'id', 'student', 'student_name', 'student_email', 'new_student_name',
            'new_student_email', 'course', 'tenant', 'status', 'enrollment_date',
            'grade', 'notes',
        ]
        read_only_fields = ['id', 'tenant', 'student_name', 'student_email', 'enrollment_date']
        # La unicidad estudiante + edición se valida en validate(): el estudiante
        # puede no existir todavía y crearse a partir de new_student_email.
        validators = []

    def get_student_name(self, obj):
        return obj.student.get_full_name() or obj.student.email

    def get_student_email(self, obj):
        return obj.student.email

    def validate_course(self, course):
        return validar_mismo_centro(self, course, 'La edición no pertenece a este centro.')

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
        return attrs

    def _student_from_email(self, name, email):
        parts = (name or '').split()
        user = get_user_model()(
            username=email,
            email=email,
            first_name=parts[0] if parts else '',
            last_name=' '.join(parts[1:]),
        )
        user.set_unusable_password()
        user.save()
        return user

    def create(self, validated_data):
        name = validated_data.pop('new_student_name', '')
        email = validated_data.pop('new_student_email', None)
        if validated_data.get('student') is None:
            validated_data['student'] = self._student_from_email(name, email)
        enrollment = super().create(validated_data)
        if not enrollment.student.is_superuser:
            Membresia.objects.get_or_create(
                tenant=enrollment.tenant,
                user=enrollment.student,
                role=Membresia.Rol.ESTUDIANTE,
            )
        return enrollment


class ScheduleSerializer(serializers.ModelSerializer):
    """Serializer para el modelo Schedule."""

    class Meta:
        model = Schedule
        fields = [
            'id', 'course', 'day_of_week', 'start_time', 'end_time',
            'classroom', 'tenant',
        ]
        read_only_fields = ['id', 'tenant']
