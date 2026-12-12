import os

os.environ.setdefault("DJANGO_SECRET_KEY", "test-secret-key")
os.environ.setdefault("HERE_API_KEY", "test-here-key")
os.environ.setdefault("DJANGO_ALLOWED_HOSTS", "testserver")
os.environ.setdefault("CORS_ALLOWED_ORIGINS", "http://localhost:5173")

from config.settings import *  # noqa: E402, F403
