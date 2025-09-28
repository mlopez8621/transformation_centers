"""
ASGI config for transformation_centers project.
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'transformation_centers.settings')

application = get_asgi_application()
