"""WSGI config for factoryiq project."""
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "factoryiq.settings")

application = get_wsgi_application()
