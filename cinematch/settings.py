"""Настройки CineMatch: ORM, CBV и пользовательская подсистема."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
SQL_DATABASE_PATH = DATA_DIR / "cinematch.sqlite"

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "cinematch-local-study-only")
DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "homepage.apps.HomepageConfig",
    "catalog.apps.CatalogConfig",
    "reviews.apps.ReviewsConfig",
    "accounts.apps.AccountsConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "cinematch.urls"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "cinematch.context_processors.site_info",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]
WSGI_APPLICATION = "cinematch.wsgi.application"
ASGI_APPLICATION = "cinematch.asgi.application"

# База ORM отдельно от неизменяемого снимка ПР7.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.environ.get(
            "DJANGO_DATABASE_PATH",
            BASE_DIR / "db.sqlite3",
        ),
    },
}
LANGUAGE_CODE = "ru-ru"
TIME_ZONE = "Europe/Moscow"
USE_I18N = True
USE_TZ = True
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Локальная диагностика включается явно, в production отключена.
ENABLE_DEBUG_TOOLBAR = DEBUG and os.environ.get("DJANGO_DEBUG_TOOLBAR") == "1"
if ENABLE_DEBUG_TOOLBAR:
    INSTALLED_APPS += ["debug_toolbar"]
    MIDDLEWARE.insert(0, "debug_toolbar.middleware.DebugToolbarMiddleware")
    INTERNAL_IPS = ["127.0.0.1", "::1"]

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
FILE_UPLOAD_MAX_MEMORY_SIZE = 2 * 1024 * 1024


# Режим нужен только для однократного перехода существующей базы (см. README).
AUTH_USER_MODEL = (
    "auth.User"
    if os.environ.get("CINEMATCH_LEGACY_AUTH") == "1"
    else "accounts.User"
)
LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "reviews:list"
LOGOUT_REDIRECT_URL = "homepage:index"
AUTH_PASSWORD_VALIDATORS = [
    {
        ("NAME"): (
            "django.contrib.auth.password_validation.UserAttributeS"
            "imilarityValidator"
        )
    },
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {
        ("NAME"): (
            "django.contrib.auth.password_validation.CommonPassword"
            "Validator"
        )
    },
    {
        ("NAME"): (
            "django.contrib.auth.password_validation.NumericPasswor"
            "dValidator"
        )
    },
]
EMAIL_BACKEND = "django.core.mail.backends.filebased.EmailBackend"
EMAIL_FILE_PATH = BASE_DIR / "sent_emails"
DEFAULT_FROM_EMAIL = "CineMatch <noreply@cinematch.local>"
CSRF_FAILURE_VIEW = "homepage.views.csrf_failure"
