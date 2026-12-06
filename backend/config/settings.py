"""Django settings for the LIMTIC platform. All secrets come from environment variables."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def env(name: str, default: object = "") -> str:
    return os.environ.get(name, str(default))


def env_bool(name, default=False):
    return env(name, str(default)).lower() in ("1", "true", "yes")


SECRET_KEY = env("DJANGO_SECRET_KEY", "dev-insecure-change-me")
DEBUG = env_bool("DJANGO_DEBUG", False)
ALLOWED_HOSTS = env("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,api").split(",")
CSRF_TRUSTED_ORIGINS = env("DJANGO_CSRF_TRUSTED_ORIGINS", "http://localhost").split(",")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "django_filters",
    "drf_spectacular",
    # Shared core (foundation)
    "apps.core",
    "apps.accounts",
    "apps.lab",
    "apps.publications",
    "apps.events",
    "apps.reports",  # Dev A: Part 2 (annual report)
    # Dev B: Part 3 (documents & search) — add "apps.documents" here
    "apps.documents",  # Dev B
    "apps.contact",  # Dev B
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

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("POSTGRES_DB", "limtic"),
        "USER": env("POSTGRES_USER", "limtic"),
        "PASSWORD": env("POSTGRES_PASSWORD", "limtic"),
        "HOST": env("POSTGRES_HOST", "localhost"),
        "PORT": env("POSTGRES_PORT", "5432"),
    }
}

AUTH_USER_MODEL = "accounts.User"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Sessions (§4.1: configurable expiry). Same-origin behind Caddy → cookie auth + CSRF, no CORS.
SESSION_COOKIE_AGE = int(env("SESSION_COOKIE_AGE", 60 * 60 * 8))
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"

LANGUAGE_CODE = "fr-fr"
TIME_ZONE = "Africa/Tunis"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# Public media (photos, logos) is served directly by Caddy.
MEDIA_URL = "/media/"
MEDIA_ROOT = Path(env("MEDIA_ROOT", BASE_DIR / "data" / "media"))
# Private files (PDFs, reports) are never under MEDIA_ROOT; served only through permission-checked views.
PRIVATE_ROOT = Path(env("PRIVATE_ROOT", BASE_DIR / "data" / "private"))

DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# CIN encryption (RA-08). Fernet key: 32 url-safe base64 bytes.
CIN_ENCRYPTION_KEY = env("CIN_ENCRYPTION_KEY", "")

MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.smtp.EmailBackend",
        "OPTIONS": {"host": env("SMTP_HOST", "localhost"), "port": int(env("SMTP_PORT", 1025))},
    },
}
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", "LIMTIC <no-reply@limtic.local>")
# Public URL of the site, used in e-mails (invitation, password reset).
SITE_URL = env("SITE_URL", "http://localhost").rstrip("/")
PASSWORD_RESET_TIMEOUT = 3 * 24 * 3600
# DOCX → PDF conversion service (Part 2). Empty = PDF generation disabled.
GOTENBERG_URL = env("GOTENBERG_URL", "")

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["apps.accounts.permissions.ReadPublicWriteAdmin"],
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
    "DEFAULT_PAGINATION_CLASS": "config.pagination.PageNumberPagination",
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    # `?format=docx|pdf|zip` is a business parameter (§17.7), not DRF content negotiation.
    "URL_FORMAT_OVERRIDE": None,
    "DEFAULT_THROTTLE_RATES": {"login": "10/min", "contact": "5/min", "qa": "10/min",
                              "doi": "20/min", "llm": "6/min"},
}

SPECTACULAR_SETTINGS = {
    "TITLE": "LIMTIC API",
    "VERSION": "0.1.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "ENUM_NAME_OVERRIDES": {
        "MembreCategorieEnum": "apps.lab.models.Membre.Categorie",
        "MembreStatutEnum": "apps.lab.models.Membre.Statut",
        "EncadrementTypeEnum": "apps.lab.models.Encadrement.Type",
        "EncadrementStatutEnum": "apps.lab.models.Encadrement.Statut",
        "PublicationTypeEnum": "apps.publications.models.Publication.Type",
        "VenueTypeEnum": "apps.publications.models.Venue.Type",
        "EvenementTypeEnum": "apps.events.models.Evenement.Type",
        "DocumentTypeEnum": "apps.documents.models.Document.Type",  # Dev B
        "DocumentStatutEnum": "apps.documents.models.Document.Statut",  # Dev B
        "VisibiliteEnum": "apps.documents.models.Visibilite",  # Dev B
        "DocumentAuteurRoleEnum": "apps.documents.models.DocumentAuteur.Role",  # Dev B
        "TraitementJobStatutEnum": "apps.documents.models.TraitementJob.Statut",  # Dev B
        "TraitementJobEtapeEnum": "apps.documents.models.TraitementJob.Etape",  # Dev B
    },
}

# Dev B: Part 3 upload limits (§24.1) and contact form recipient (§3.9).
DOCUMENT_MAX_UPLOAD_SIZE = int(env("DOCUMENT_MAX_UPLOAD_SIZE", 100 * 1024 * 1024))  # Dev B
DOCUMENT_MAX_FILES_PER_UPLOAD = 20  # Dev B
CONTACT_EMAIL = env("CONTACT_EMAIL", "contact@limtic.local")  # Dev B
SEARCH_RELAXED_FALLBACK = True  # Dev B: OR fallback when no document has every term (§31.4)
SEARCH_FUZZY_FALLBACK = True  # Dev B: typo-tolerant retry when still empty (§26.2)
# Part 3 NLP (§26.3–26.6). Local model only: no document text is sent to an external service.
# One feature flag per component (§31.4), so a component that hurts the metrics can be turned off.
EMBEDDINGS_ENABLED = env_bool("EMBEDDINGS_ENABLED", True)
EMBEDDING_MODEL = env("EMBEDDING_MODEL", "intfloat/multilingual-e5-small")
SEARCH_DEFAULT_MODE = env("SEARCH_DEFAULT_MODE", "hybrid")  # lexical | semantic | hybrid
SEARCH_SEMANTIC_MIN_SIM = float(env("SEARCH_SEMANTIC_MIN_SIM", 0.82))  # calibrated in eval/
SEARCH_RRF_K = 60
# Hybrid mode: when the words matched something, a meaning-only hit must be clearly close to
# join the list; below this it is noise (e5-small puts unrelated texts around 0.82-0.83).
SEARCH_HYBRID_EXTRA_MIN_SIM = float(env("SEARCH_HYBRID_EXTRA_MIN_SIM", 0.84))
AUTO_SUMMARY_ENABLED = True
# Questions-réponses (§26.7): a local model served by Ollama (compose profile "llm").
# Empty LLM_URL, or the model down: the endpoint returns the passages without generating.
LLM_URL = env("LLM_URL", "")
LLM_MODEL = env("LLM_MODEL", "qwen2.5:1.5b-instruct")
LLM_TIMEOUT = int(env("LLM_TIMEOUT", 60))  # below gunicorn's 120 s
LLM_MAX_TOKENS = 400
QA_SOURCES = 5
QA_MIN_SIM = float(env("QA_MIN_SIM", SEARCH_SEMANTIC_MIN_SIM))
AUTO_KEYWORDS_ENABLED = True
AXE_SUGGESTION_ENABLED = True
AXE_SUGGESTION_MIN_SIM = 0.80
# DOI import (public metadata only; only the DOI is sent).
CROSSREF_URL = env("CROSSREF_URL", "https://api.crossref.org")
CROSSREF_TIMEOUT = 10
# Title + abstract vectors this close flag a probable duplicate (preprint vs final version).
DUPLICATE_MIN_SIM = float(env("DUPLICATE_MIN_SIM", 0.95))

LOGGING = {
    "version": 1,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "INFO"},
}
