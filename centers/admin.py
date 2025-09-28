from django.contrib import admin
from .models import TransformationCenter, Program, Course, Enrollment, Schedule


@admin.register(TransformationCenter)
class TransformationCenterAdmin(admin.ModelAdmin):
    list_display = ('name', 'city', 'manager', 'capacity', 'is_active', 'created_at')
    list_filter = ('is_active', 'city', 'created_at')
    search_fields = ('name', 'city', 'manager__first_name', 'manager__last_name')
    ordering = ('name',)
    raw_id_fields = ('manager',)


@admin.register(Program)
class ProgramAdmin(admin.ModelAdmin):
    list_display = ('name', 'program_type', 'duration_hours', 'difficulty_level', 'is_active', 'created_at')
    list_filter = ('program_type', 'difficulty_level', 'is_active', 'created_at')
    search_fields = ('name', 'description')
    ordering = ('name',)


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('name', 'program', 'center', 'instructor', 'start_date', 'status', 'current_students', 'max_students')
    list_filter = ('status', 'start_date', 'program__program_type', 'center')
    search_fields = ('name', 'program__name', 'center__name', 'instructor__first_name', 'instructor__last_name')
    ordering = ('-start_date',)
    raw_id_fields = ('instructor',)
    date_hierarchy = 'start_date'


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ('student', 'course', 'status', 'enrollment_date', 'grade')
    list_filter = ('status', 'enrollment_date', 'course__program__program_type')
    search_fields = ('student__first_name', 'student__last_name', 'course__name')
    ordering = ('-enrollment_date',)
    raw_id_fields = ('student', 'course')


@admin.register(Schedule)
class ScheduleAdmin(admin.ModelAdmin):
    list_display = ('course', 'day_of_week', 'start_time', 'end_time', 'classroom')
    list_filter = ('day_of_week', 'course__center')
    search_fields = ('course__name', 'classroom')
    ordering = ('day_of_week', 'start_time')
