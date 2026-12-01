from django.contrib.auth import get_user_model
from rest_framework import serializers
from tenants.models import Membresia
from .models import Program, Course, Enrollment, Schedule, TransformationCenter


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
            'id', 'name', 'description', 'program_type', 'duration_hours',
            'difficulty_level', 'prerequisites', 'is_active', 'tenant',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'tenant', 'created_at', 'updated_at']


class CourseSerializer(serializers.ModelSerializer):
    """Serializer para el modelo Course."""

    center = serializers.PrimaryKeyRelatedField(
        queryset=TransformationCenter.objects.all(),
        required=False,
    )

    class Meta:
        model = Course
        fields = [
            'id', 'name', 'program', 'center', 'tenant', 'start_date', 'end_date',
            'max_students', 'current_students', 'status', 'instructor',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'tenant', 'current_students', 'created_at', 'updated_at']

    def validate_program(self, program):
        return validar_mismo_centro(self, program, 'El programa no pertenece a este centro.')

    def create(self, validated_data):
        if not validated_data.get('center'):
            tenant = validated_data['tenant']
            center, _ = TransformationCenter.objects.get_or_create(
                email=tenant.email,
                defaults={
                    'name': tenant.name,
                    'description': tenant.description,
                    'address': tenant.address,
                    'city': tenant.city,
                    'postal_code': '00000',
                    'phone': tenant.phone,
                    'capacity': 100,
                },
            )
            validated_data['center'] = center
        return super().create(validated_data)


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
