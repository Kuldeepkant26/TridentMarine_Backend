import os
import sys
from pathlib import Path

# Add the project directory to the sys.path
BASE_DIR = Path(__file__).resolve().parent
sys.path.append(str(BASE_DIR))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'boat_management.settings')

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()

# This is for Vercel
app = application
