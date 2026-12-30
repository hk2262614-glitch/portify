"""ASGI config for Portify AI."""
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'portify_ai.settings')

application = get_asgi_application()
