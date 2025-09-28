from rest_framework import serializers
from django.contrib.auth import get_user_model
from centers.models import TransformationCenter, Program, Course, Enrollment, Schedule

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User model."""
    
    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'role', 'phone', 'is_active']
        read_only_fields = ['id']


class TransformationCenterSerializer(serializers.ModelSerializer):
    """Serializer for TransformationCenter model."""
    manager_name = serializers.CharField(source='manager.get_full_name', read_only=True)
    
    class Meta:
        model = TransformationCenter
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class ProgramSerializer(serializers.ModelSerializer):
    """Serializer for Program model."""
    
    class Meta:
        model = Program
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class ScheduleSerializer(serializers.ModelSerializer):
    """Serializer for Schedule model."""
    
    class Meta:
        model = Schedule
        fields = '__all__'


class CourseSerializer(serializers.ModelSerializer):
    """Serializer for Course model."""
    instructor_name = serializers.CharField(source='instructor.get_full_name', read_only=True)
    program_name = serializers.CharField(source='program.name', read_only=True)
    center_name = serializers.CharField(source='center.name', read_only=True)
    schedules = ScheduleSerializer(many=True, read_only=True)
    available_spots = serializers.ReadOnlyField()
    is_full = serializers.ReadOnlyField()
    
    class Meta:
        model = Course
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at', 'current_students']


class EnrollmentSerializer(serializers.ModelSerializer):
    """Serializer for Enrollment model."""
    student_name = serializers.CharField(source='student.get_full_name', read_only=True)
    course_name = serializers.CharField(source='course.name', read_only=True)
    
    class Meta:
        model = Enrollment
        fields = '__all__'
        read_only_fields = ['enrollment_date']


class CourseDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for Course model with enrollments."""
    instructor_name = serializers.CharField(source='instructor.get_full_name', read_only=True)
    program_name = serializers.CharField(source='program.name', read_only=True)
    center_name = serializers.CharField(source='center.name', read_only=True)
    schedules = ScheduleSerializer(many=True, read_only=True)
    enrollments = EnrollmentSerializer(many=True, read_only=True)
    available_spots = serializers.ReadOnlyField()
    is_full = serializers.ReadOnlyField()
    
    class Meta:
        model = Course
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at', 'current_students']
