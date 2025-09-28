from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from centers.models import TransformationCenter, Program, Course, Schedule
from datetime import datetime, timedelta
import random

User = get_user_model()


class Command(BaseCommand):
    help = 'Create sample data for transformation centers'

    def handle(self, *args, **options):
        self.stdout.write('Creating sample data...')
        
        # Create users
        self.create_users()
        
        # Create transformation centers
        self.create_centers()
        
        # Create programs
        self.create_programs()
        
        # Create courses
        self.create_courses()
        
        self.stdout.write(
            self.style.SUCCESS('Successfully created sample data!')
        )

    def create_users(self):
        """Create sample users."""
        users_data = [
            {
                'email': 'admin@transformation.com',
                'username': 'admin',
                'first_name': 'Admin',
                'last_name': 'User',
                'role': 'admin',
                'is_staff': True,
                'is_superuser': True,
            },
            {
                'email': 'manager1@transformation.com',
                'username': 'manager1',
                'first_name': 'María',
                'last_name': 'García',
                'role': 'manager',
                'phone': '+34 600 123 456',
            },
            {
                'email': 'instructor1@transformation.com',
                'username': 'instructor1',
                'first_name': 'Carlos',
                'last_name': 'López',
                'role': 'instructor',
                'phone': '+34 600 234 567',
            },
            {
                'email': 'student1@transformation.com',
                'username': 'student1',
                'first_name': 'Ana',
                'last_name': 'Martín',
                'role': 'student',
                'phone': '+34 600 345 678',
            },
            {
                'email': 'student2@transformation.com',
                'username': 'student2',
                'first_name': 'Luis',
                'last_name': 'Rodríguez',
                'role': 'student',
                'phone': '+34 600 456 789',
            },
        ]
        
        for user_data in users_data:
            user, created = User.objects.get_or_create(
                email=user_data['email'],
                defaults=user_data
            )
            if created:
                user.set_password('password123')
                user.save()
                self.stdout.write(f'Created user: {user.get_full_name()}')
            else:
                self.stdout.write(f'User already exists: {user.get_full_name()}')

    def create_centers(self):
        """Create sample transformation centers."""
        centers_data = [
            {
                'name': 'Centro de Transformación Digital Madrid',
                'description': 'Centro especializado en transformación digital y nuevas tecnologías.',
                'address': 'Calle Gran Vía, 123',
                'city': 'Madrid',
                'postal_code': '28013',
                'phone': '+34 91 123 4567',
                'email': 'madrid@transformation.com',
                'website': 'https://madrid.transformation.com',
                'capacity': 200,
            },
            {
                'name': 'Centro de Innovación Barcelona',
                'description': 'Centro de innovación y emprendimiento tecnológico.',
                'address': 'Passeig de Gràcia, 456',
                'city': 'Barcelona',
                'postal_code': '08008',
                'phone': '+34 93 234 5678',
                'email': 'barcelona@transformation.com',
                'website': 'https://barcelona.transformation.com',
                'capacity': 150,
            },
            {
                'name': 'Centro Tecnológico Valencia',
                'description': 'Centro de formación en tecnologías emergentes.',
                'address': 'Avenida del Puerto, 789',
                'city': 'Valencia',
                'postal_code': '46023',
                'phone': '+34 96 345 6789',
                'email': 'valencia@transformation.com',
                'website': 'https://valencia.transformation.com',
                'capacity': 100,
            },
        ]
        
        manager = User.objects.filter(role='manager').first()
        
        for center_data in centers_data:
            center, created = TransformationCenter.objects.get_or_create(
                name=center_data['name'],
                defaults={
                    **center_data,
                    'manager': manager,
                }
            )
            if created:
                self.stdout.write(f'Created center: {center.name}')
            else:
                self.stdout.write(f'Center already exists: {center.name}')

    def create_programs(self):
        """Create sample programs."""
        programs_data = [
            {
                'name': 'Desarrollo Web Full Stack',
                'description': 'Programa completo de desarrollo web con tecnologías modernas.',
                'program_type': 'technical',
                'duration_hours': 400,
                'difficulty_level': 3,
                'prerequisites': 'Conocimientos básicos de programación',
            },
            {
                'name': 'Inteligencia Artificial y Machine Learning',
                'description': 'Curso avanzado de IA y ML con Python y TensorFlow.',
                'program_type': 'certification',
                'duration_hours': 300,
                'difficulty_level': 4,
                'prerequisites': 'Conocimientos de Python y matemáticas',
            },
            {
                'name': 'Ciberseguridad',
                'description': 'Programa especializado en seguridad informática.',
                'program_type': 'technical',
                'duration_hours': 250,
                'difficulty_level': 3,
                'prerequisites': 'Conocimientos de redes y sistemas',
            },
            {
                'name': 'Marketing Digital',
                'description': 'Curso de marketing digital y redes sociales.',
                'program_type': 'course',
                'duration_hours': 120,
                'difficulty_level': 2,
                'prerequisites': 'Ninguno',
            },
            {
                'name': 'Taller de Blockchain',
                'description': 'Taller intensivo de tecnología blockchain.',
                'program_type': 'workshop',
                'duration_hours': 40,
                'difficulty_level': 3,
                'prerequisites': 'Conocimientos básicos de programación',
            },
        ]
        
        for program_data in programs_data:
            program, created = Program.objects.get_or_create(
                name=program_data['name'],
                defaults=program_data
            )
            if created:
                self.stdout.write(f'Created program: {program.name}')
            else:
                self.stdout.write(f'Program already exists: {program.name}')

    def create_courses(self):
        """Create sample courses."""
        centers = list(TransformationCenter.objects.all())
        programs = list(Program.objects.all())
        instructor = User.objects.filter(role='instructor').first()
        
        if not centers or not programs or not instructor:
            self.stdout.write('Missing required data (centers, programs, or instructor)')
            return
        
        courses_data = []
        start_date = datetime.now() + timedelta(days=30)
        
        for i, program in enumerate(programs):
            center = random.choice(centers)
            course_start = start_date + timedelta(days=i*7)
            course_end = course_start + timedelta(days=program.duration_hours//8)
            
            course_data = {
                'program': program,
                'center': center,
                'name': f'{program.name} - Edición {i+1}',
                'start_date': course_start,
                'end_date': course_end,
                'max_students': random.randint(15, 30),
                'instructor': instructor,
                'status': 'scheduled',
            }
            
            course, created = Course.objects.get_or_create(
                name=course_data['name'],
                defaults=course_data
            )
            
            if created:
                self.stdout.write(f'Created course: {course.name}')
                
                # Create schedules for the course
                self.create_schedules(course)
            else:
                self.stdout.write(f'Course already exists: {course.name}')

    def create_schedules(self, course):
        """Create sample schedules for a course."""
        days = ['monday', 'wednesday', 'friday']
        start_times = ['09:00', '14:00', '18:00']
        
        for i, day in enumerate(days):
            start_time = start_times[i % len(start_times)]
            end_time = f"{int(start_time.split(':')[0]) + 2}:00"
            
            schedule_data = {
                'course': course,
                'day_of_week': day,
                'start_time': start_time,
                'end_time': end_time,
                'classroom': f'Aula {i+1}',
            }
            
            schedule, created = Schedule.objects.get_or_create(
                course=course,
                day_of_week=day,
                defaults=schedule_data
            )
            
            if created:
                self.stdout.write(f'Created schedule: {schedule}')
