from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.contrib.auth import get_user_model
from centers.models import TransformationCenter, Program, Course, Enrollment, Schedule
from .serializers import (
    UserSerializer, TransformationCenterSerializer, ProgramSerializer,
    CourseSerializer, CourseDetailSerializer, EnrollmentSerializer, ScheduleSerializer
)

User = get_user_model()


class UserViewSet(viewsets.ModelViewSet):
    """ViewSet for User model."""
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.AllowAny]  # Permitir acceso público para desarrollo
    
    def get_queryset(self):
        queryset = User.objects.all()
        role = self.request.query_params.get('role', None)
        if role:
            queryset = queryset.filter(role=role)
        return queryset


class TransformationCenterViewSet(viewsets.ModelViewSet):
    """ViewSet for TransformationCenter model."""
    queryset = TransformationCenter.objects.all()
    serializer_class = TransformationCenterSerializer
    permission_classes = [permissions.AllowAny]  # Permitir acceso público para desarrollo
    
    def get_queryset(self):
        queryset = TransformationCenter.objects.all()
        is_active = self.request.query_params.get('is_active', None)
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        return queryset


class ProgramViewSet(viewsets.ModelViewSet):
    """ViewSet for Program model."""
    queryset = Program.objects.all()
    serializer_class = ProgramSerializer
    permission_classes = [permissions.AllowAny]  # Permitir acceso público para desarrollo
    
    def get_queryset(self):
        queryset = Program.objects.all()
        program_type = self.request.query_params.get('program_type', None)
        is_active = self.request.query_params.get('is_active', None)
        
        if program_type:
            queryset = queryset.filter(program_type=program_type)
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        
        return queryset


class CourseViewSet(viewsets.ModelViewSet):
    """ViewSet for Course model."""
    queryset = Course.objects.all()
    permission_classes = [permissions.AllowAny]  # Permitir acceso público para desarrollo
    
    def get_serializer_class(self):
        if self.action == 'retrieve':
            return CourseDetailSerializer
        return CourseSerializer
    
    def get_queryset(self):
        queryset = Course.objects.all()
        status = self.request.query_params.get('status', None)
        center = self.request.query_params.get('center', None)
        program = self.request.query_params.get('program', None)
        
        if status:
            queryset = queryset.filter(status=status)
        if center:
            queryset = queryset.filter(center_id=center)
        if program:
            queryset = queryset.filter(program_id=program)
        
        return queryset
    
    @action(detail=True, methods=['post'])
    def enroll(self, request, pk=None):
        """Enroll a student in a course."""
        course = self.get_object()
        student_id = request.data.get('student_id')
        
        if not student_id:
            return Response(
                {'error': 'student_id is required'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            student = User.objects.get(id=student_id, role='student')
        except User.DoesNotExist:
            return Response(
                {'error': 'Student not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )
        
        if course.is_full:
            return Response(
                {'error': 'Course is full'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        enrollment, created = Enrollment.objects.get_or_create(
            student=student,
            course=course,
            defaults={'status': 'pending'}
        )
        
        if not created:
            return Response(
                {'error': 'Student is already enrolled in this course'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        course.current_students += 1
        course.save()
        
        serializer = EnrollmentSerializer(enrollment)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['post'])
    def unenroll(self, request, pk=None):
        """Unenroll a student from a course."""
        course = self.get_object()
        student_id = request.data.get('student_id')
        
        if not student_id:
            return Response(
                {'error': 'student_id is required'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            enrollment = Enrollment.objects.get(
                student_id=student_id,
                course=course
            )
        except Enrollment.DoesNotExist:
            return Response(
                {'error': 'Enrollment not found'}, 
                status=status.HTTP_404_NOT_FOUND
            )
        
        enrollment.delete()
        course.current_students -= 1
        course.save()
        
        return Response({'message': 'Student unenrolled successfully'})


class EnrollmentViewSet(viewsets.ModelViewSet):
    """ViewSet for Enrollment model."""
    queryset = Enrollment.objects.all()
    serializer_class = EnrollmentSerializer
    permission_classes = [permissions.AllowAny]  # Permitir acceso público para desarrollo
    
    def get_queryset(self):
        queryset = Enrollment.objects.all()
        status = self.request.query_params.get('status', None)
        student = self.request.query_params.get('student', None)
        course = self.request.query_params.get('course', None)
        
        if status:
            queryset = queryset.filter(status=status)
        if student:
            queryset = queryset.filter(student_id=student)
        if course:
            queryset = queryset.filter(course_id=course)
        
        return queryset
    
    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """Approve an enrollment."""
        enrollment = self.get_object()
        enrollment.status = 'approved'
        enrollment.save()
        
        serializer = EnrollmentSerializer(enrollment)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Reject an enrollment."""
        enrollment = self.get_object()
        enrollment.status = 'rejected'
        enrollment.save()
        
        serializer = EnrollmentSerializer(enrollment)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        """Mark an enrollment as completed."""
        enrollment = self.get_object()
        grade = request.data.get('grade')
        
        enrollment.status = 'completed'
        if grade is not None:
            enrollment.grade = grade
        enrollment.save()
        
        serializer = EnrollmentSerializer(enrollment)
        return Response(serializer.data)


class ScheduleViewSet(viewsets.ModelViewSet):
    """ViewSet for Schedule model."""
    queryset = Schedule.objects.all()
    serializer_class = ScheduleSerializer
    permission_classes = [permissions.AllowAny]  # Permitir acceso público para desarrollo
    
    def get_queryset(self):
        queryset = Schedule.objects.all()
        course = self.request.query_params.get('course', None)
        day_of_week = self.request.query_params.get('day_of_week', None)
        
        if course:
            queryset = queryset.filter(course_id=course)
        if day_of_week:
            queryset = queryset.filter(day_of_week=day_of_week)
        
        return queryset
