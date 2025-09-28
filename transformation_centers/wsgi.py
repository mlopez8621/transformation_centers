"""
WSGI config for transformation_centers project.
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'transformation_centers.settings')

application = get_wsgi_application()
