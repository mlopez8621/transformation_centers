from django.core.management.base import BaseCommand
from django.core import serializers
from centers.models import TransformationCenter, Program, Course, Enrollment, Schedule
from users.models import User
import json
from datetime import datetime


class Command(BaseCommand):
    help = 'Export all data to JSON files'

    def add_arguments(self, parser):
        parser.add_argument(
            '--output-dir',
            type=str,
            default='exports',
            help='Directory to save exported files'
        )

    def handle(self, *args, **options):
        output_dir = options['output_dir']
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        self.stdout.write(f'Exporting data to {output_dir}...')
        
        # Export users
        self.export_model(User, f'{output_dir}/users_{timestamp}.json')
        
        # Export transformation centers
        self.export_model(TransformationCenter, f'{output_dir}/centers_{timestamp}.json')
        
        # Export programs
        self.export_model(Program, f'{output_dir}/programs_{timestamp}.json')
        
        # Export courses
        self.export_model(Course, f'{output_dir}/courses_{timestamp}.json')
        
        # Export enrollments
        self.export_model(Enrollment, f'{output_dir}/enrollments_{timestamp}.json')
        
        # Export schedules
        self.export_model(Schedule, f'{output_dir}/schedules_{timestamp}.json')
        
        self.stdout.write(
            self.style.SUCCESS(f'Successfully exported data to {output_dir}!')
        )

    def export_model(self, model, filename):
        """Export a model to JSON file."""
        try:
            data = serializers.serialize('json', model.objects.all())
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(data)
            self.stdout.write(f'Exported {model.__name__} to {filename}')
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error exporting {model.__name__}: {e}')
            )
