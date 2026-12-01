from django.contrib.auth import get_user_model
from rest_framework import serializers
from tenants.models import Membresia
from .models import Program, Course, Enrollment, Schedule, TransformationCenter


class ProgramSerializer(serializers.ModelSerializer):
    """Serializer para el modelo Program."""

    class Meta:
        model = Program
        fields = [
            'id', 'name', 'description', 'program_type', 'duration_hours',
            'difficulty_level', 'prerequisites', 'is_active', 'tenant',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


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
        read_only_fields = ['id', 'current_students', 'created_at', 'updated_at']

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
        read_only_fields = ['id', 'student_name', 'student_email', 'enrollment_date']

    def get_student_name(self, obj):
        return obj.student.get_full_name() or obj.student.email

    def get_student_email(self, obj):
        return obj.student.email

    def _student_from_email(self, name, email):
        User = get_user_model()
        parts = (name or '').split()
        user, created = User.objects.get_or_create(
            email=email,
            defaults={
                'username': email,
                'first_name': parts[0] if parts else '',
                'last_name': ' '.join(parts[1:]) if len(parts) > 1 else '',
                'role': 'student',
            },
        )
        if created:
            user.set_unusable_password()
            user.save()
        return user

    def to_internal_value(self, data):
        ret = super().to_internal_value(data)
        if not ret.get('student') and ret.get('new_student_email'):
            ret['student'] = self._student_from_email(
                ret.get('new_student_name', ''),
                ret['new_student_email'],
            )
        return ret

    def validate(self, attrs):
        if self.instance is None and not attrs.get('student'):
            raise serializers.ValidationError({'new_student_email': 'Indica el correo del estudiante.'})
        return attrs

    def create(self, validated_data):
        validated_data.pop('new_student_name', None)
        validated_data.pop('new_student_email', None)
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
        read_only_fields = ['id']
