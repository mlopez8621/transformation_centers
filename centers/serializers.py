from rest_framework import serializers
from .models import Program, Course, Enrollment, Schedule


class ProgramSerializer(serializers.ModelSerializer):
    """
    Serializer para el modelo Program
    """
    class Meta:
        model = Program
        fields = [
            'id', 'name', 'description', 'duration', 'price',
            'tenant', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class CourseSerializer(serializers.ModelSerializer):
    """
    Serializer para el modelo Course
    """
    class Meta:
        model = Course
        fields = [
            'id', 'name', 'description', 'duration', 'price',
            'program', 'tenant', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class EnrollmentSerializer(serializers.ModelSerializer):
    """
    Serializer para el modelo Enrollment
    """
    class Meta:
        model = Enrollment
        fields = [
            'id', 'student_name', 'student_email', 'student_phone',
            'course', 'tenant', 'status', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class ScheduleSerializer(serializers.ModelSerializer):
    """
    Serializer para el modelo Schedule
    """
    class Meta:
        model = Schedule
        fields = [
            'id', 'course', 'start_date', 'end_date', 'start_time',
            'end_time', 'days_of_week', 'tenant', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
