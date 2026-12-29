import os
from datetime import timedelta


class Config:
    """Configuration for the Milestone 1 local Flask application."""

    SECRET_KEY = os.environ.get("FLASK_SECRET_KEY")
    DATABASE = os.environ.get("CLOUDBANK_DATABASE", "instance/cloudbank.sqlite3")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "false").lower() == "true"
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=30)
    SESSION_REFRESH_EACH_REQUEST = True
    MAX_CONTENT_LENGTH = 1024 * 1024
