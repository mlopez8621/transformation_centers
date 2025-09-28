#!/usr/bin/env python
"""
Script simple para configurar la base de datos sin entorno virtual
"""
import os
import sys

# Agregar el directorio actual al path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Configurar variables de entorno
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'transformation_centers.settings')

try:
    import django
    from django.conf import settings
    from django.core.management import execute_from_command_line
    
    django.setup()
    
    print("🔧 Configurando la base de datos...")
    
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
    
except ImportError as e:
    print(f"❌ Error importando Django: {e}")
    print("💡 Asegúrate de que Django esté instalado y el entorno virtual esté activado")
    sys.exit(1)
except Exception as e:
    print(f"❌ Error configurando la base de datos: {e}")
    sys.exit(1)
