import os
from django.core.asgi import get_asgi_application
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "metadata_editor.settings")
application = get_asgi_application()
