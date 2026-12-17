import os
from datetime import timedelta, timezone


def _flag(name: str, default: str = "0") -> bool:
    return os.environ.get(name, default) == "1"


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-cambiar-en-produccion")
    APP_BASE_URL = os.environ.get("APP_BASE_URL", "http://127.0.0.1:5000")

    MONGODB_URI = os.environ.get(
        "MONGODB_URI",
        "mongodb://localhost:27017/sistema_contable_db?directConnection=true",
    )
    MONGODB_DB = os.environ.get("MONGODB_DB", "sistema_contable_db")

    TIMEZONE_UTC = timezone.utc

    # Sesión y cookies
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _flag("SESSION_COOKIE_SECURE", "0")
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)

    # Remember me
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_SECURE = _flag("SESSION_COOKIE_SECURE", "0")
    REMEMBER_COOKIE_DURATION = timedelta(days=7)

    # CSRF
    WTF_CSRF_ENABLED = True

    # Recuperación de contraseña
    RESET_TOKEN_TTL_SECONDS = 3600

    # Rate limit (login por IP)
    LOGIN_RATE_LIMIT = 10
    LOGIN_RATE_WINDOW_SECONDS = 900


class DevelopmentConfig(Config):
    DEBUG = True
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # 2 MB para logos


class ProductionConfig(Config):
    DEBUG = False


class TestingConfig(Config):
    TESTING = True
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # 2 MB para logos
    MONGODB_DB = "sistema_contable_test"
    WTF_CSRF_ENABLED = False


config = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
    "default": DevelopmentConfig,
}