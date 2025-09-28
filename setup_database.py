#!/usr/bin/env python
"""
Script para configurar la base de datos PostgreSQL
"""
import os
import sys
import django
from django.conf import settings
from django.core.management import execute_from_command_line

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'transformation_centers.settings')
django.setup()

def setup_database():
    """Configurar la base de datos y crear las tablas."""
    print("🔧 Configurando la base de datos...")
    
    try:
        # Crear migraciones
        print("📝 Creando migraciones...")
        execute_from_command_line(['manage.py', 'makemigrations'])
        
        # Aplicar migraciones
        print("🗄️ Aplicando migraciones...")
        execute_from_command_line(['manage.py', 'migrate'])
        
        # Crear superusuario
        print("👤 Creando superusuario...")
        execute_from_command_line(['manage.py', 'createsuperuser', '--noinput', '--username', 'admin', '--email', 'admin@transformation.com'])
        
        # Crear datos de ejemplo
        print("📊 Creando datos de ejemplo...")
        execute_from_command_line(['manage.py', 'create_sample_data'])
        
        print("✅ ¡Base de datos configurada exitosamente!")
        print("\n📋 Información de acceso:")
        print("   Usuario: admin")
        print("   Email: admin@transformation.com")
        print("   Contraseña: (se generará automáticamente)")
        print("\n🌐 Para acceder al admin: http://localhost:8000/admin")
        
    except Exception as e:
        print(f"❌ Error configurando la base de datos: {e}")
        sys.exit(1)

if __name__ == '__main__':
    setup_database()

