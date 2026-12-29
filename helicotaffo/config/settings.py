import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.core.management.utils import get_random_secret_key

BASE_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = BASE_DIR / "assets"
MEDIA_ROOT = BASE_DIR / "media"
STATIC_ROOT = BASE_DIR / "static"
STATIC_URL = "static/"


def read_secret_key() -> str:
    configured = os.environ.get("DJANGO_SECRET_KEY")
    if configured:
        return configured

    path = MEDIA_ROOT / ".secret_key"
    if not path.exists():
        MEDIA_ROOT.mkdir(parents=True, exist_ok=True)
        path.write_text(get_random_secret_key(), encoding="utf-8")

    return path.read_text(encoding="utf-8")


SECRET_KEY = read_secret_key()
DEBUG = os.environ.get("DJANGO_DEBUG") == "true"
ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,helicotaffo").split(",")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework.authtoken",
    "outreach",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ]
        },
    }
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("POSTGRES_DB", "helicotaffo"),
        "USER": os.environ.get("POSTGRES_USER", "helicotaffo"),
        "PASSWORD": os.environ.get("POSTGRES_PASSWORD", "helicotaffo"),
        "HOST": os.environ.get("POSTGRES_HOST", "localhost"),
        "PORT": os.environ.get("POSTGRES_PORT", "5433"),
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Europe/Paris"
USE_TZ = True

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.TokenAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 50,
}

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"timed": {"format": "%(asctime)s - %(levelname)s - %(message)s"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "timed"}},
    "loggers": {"outreach": {"handlers": ["console"], "level": "INFO"}},
}

LAUNCH_MODE = os.environ.get("LAUNCH_MODE") or "DEV"
if LAUNCH_MODE not in ("DEV", "PROD"):
    raise ImproperlyConfigured("LAUNCH_MODE must be DEV or PROD")
IS_TEST_MODE = LAUNCH_MODE == "DEV"

FULLNAME = os.environ.get("FULLNAME", "")
JOB = os.environ.get("JOB", "")
PRO_EMAIL = os.environ.get("PRO_EMAIL", "")
DEV_EMAIL = os.environ.get("DEV_EMAIL", "")
ERROR_EMAIL = os.environ.get("ERROR_EMAIL", "")

OLLAMA_URL = os.environ.get("OLLAMA_URL") or "http://host.docker.internal:11434"
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL") or "llama3.2:3b"

MAIL_MIN = int(os.environ.get("MAIL_MIN") or 10)
MAIL_MAX = int(os.environ.get("MAIL_MAX") or 15)
SESSION_TIME = int(os.environ.get("SESSION_TIME") or (6 if IS_TEST_MODE else 7200))
CERTIFICATION_FILE = os.environ.get("CERTIFICATION_FILE") or "attachment.pdf"

DEFAULT_FROM_EMAIL = PRO_EMAIL
SERVER_EMAIL = PRO_EMAIL
ADMINS = [ERROR_EMAIL] if ERROR_EMAIL else []
MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.smtp.EmailBackend",
        "OPTIONS": {
            "host": "smtp.gmail.com",
            "port": 465,
            "use_ssl": True,
            "username": PRO_EMAIL,
            "password": os.environ.get("PRO_PASSWORD", ""),
            "timeout": 60,
        },
    }
}
