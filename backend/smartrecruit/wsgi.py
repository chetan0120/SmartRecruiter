"""
WSGI config for SmartRecruit project.
"""
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'smartrecruit.settings')

application = get_wsgi_application()

