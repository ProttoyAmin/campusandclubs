"""
Base settings shared by dev.py and prod.py.
Nothing environment-specific (DEBUG, DB, CORS, email backend, etc.) lives here.
"""

from allauth.core.internal.cryptokit import UserCodeFormat
import datetime
from os import getenv
from pathlib import Path

import cloudinary

# core/settings/base.py -> core/settings -> core -> project root
BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = getenv("DJANGO_SECRET_KEY", "")


AUTH_USER_MODEL = "accounts.User"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
ROOT_URLCONF = "core.urls"
WSGI_APPLICATION = "core.wsgi.application"
ASGI_APPLICATION = "core.asgi.application"

# --------------------------------------------------------------------------
# Applications
# --------------------------------------------------------------------------

DJANGO_APPS = [
    "daphne",
    'django.contrib.sites',
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

THIRD_PARTY_APPS = [
    "cloudinary",
    "rest_framework",
    "corsheaders",
    "rest_framework.authtoken",
    "rest_framework_simplejwt.token_blacklist",
    "channels",
    "drf_spectacular",
    "anymail",
    "allauth",
    "allauth.account",
    "allauth.socialaccount",
    "allauth.mfa",
    "allauth.headless",
    "allauth.socialaccount.providers.google",
]

LOCAL_APPS = [
    "apps.accounts",
    "apps.clubs",
    "apps.interactions",
    "apps.media",
    "apps.posts",
    "apps.connections",
    "apps.notifications",
    "apps.institutes",
    "apps.communications",
    "apps.realtime",
    "apps.taxonomy",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

# --------------------------------------------------------------------------
# Middleware
# --------------------------------------------------------------------------

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "allauth.account.middleware.AccountMiddleware",


    "core.middlewares.device_middleware.DeviceCookieMiddleware",
    "apps.accounts.middleware.SessionActivityMiddleware",
]

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        # core/templates holds the layouts every app extends (emails/base.html).
        "DIRS": [BASE_DIR / "core" / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
            # Design-system template tags, usable from any app's templates.
            "libraries": {
                "email_ui": "core.design.templatetags.email_ui",
            },
        },
    },
]

AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
    "allauth.account.auth_backends.AuthenticationBackend",
]

# --------------------------------------------------------------------------
# DRF / JWT / drf-spectacular
# --------------------------------------------------------------------------

SPECTACULAR_SETTINGS = {
    "TITLE": "Campus & Clubs API",
    "DESCRIPTION": "Campus & Clubs Backend API",
    "SCHEMA_PATH_PREFIX": r"/api/v1",
    "COMPONENT_SPLIT_REQUEST": True,
    "VERSION": "1.0.0",
    # "POSTPROCESSING_HOOKS": [
    #     "core.openapi.hook.merge_allauth_spec",
    # ],
}

# Only used by apps.notifications.consumers (websocket token). Web auth is
# Django sessions; the mobile app will use allauth's headless JWT strategy
# (HEADLESS_TOKEN_STRATEGY below), not simplejwt.
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": datetime.timedelta(minutes=60),
    "REFRESH_TOKEN_LIFETIME": datetime.timedelta(days=30),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "ALGORITHM": "HS256",
    "AUTH_HEADER_TYPES": ("Bearer",),
}

# --------------------------------------------------------------------------
# django-allauth (headless)
# --------------------------------------------------------------------------

SITE_ID = 1
DOMAIN = getenv("DOMAIN", "127.0.0.1")
SITE_NAME = getenv("SITE_NAME")

ALLAUTH_USER_CODE_FORMAT = UserCodeFormat(numeric=True, dashed=False, length=6)

ALLAUTH_HEADLESS_ONLY = True
HEADLESS_CLIENTS = ('app', 'browser')
HEADLESS_SERVE_SPECIFICATION = True
HEADLESS_SERVE_CSRF_TOKEN = True
SOCIALACCOUNT_ONLY = False
# HEADLESS_TOKEN_STRATEGY = (
#     "allauth.headless.tokens.strategies.jwt.JWTTokenStrategy"
# )

# HEADLESS_JWT_ALGORITHM = "RS256"

# HEADLESS_JWT_PRIVATE_KEY = (BASE_DIR / "jwt-private.pem").read_text(encoding="utf-8")

ACCOUNT_SIGNUP_FIELDS = [
    "email*",
    "username*",
    "password1*",
    "password2*",
]
ACCOUNT_LOGIN_METHODS = {"username", "email"}

ACCOUNT_UNIQUE_EMAIL = True

ACCOUNT_EMAIL_VERIFICATION = "mandatory"
ACCOUNT_EMAIL_VERIFICATION_SUPPORTS_RESEND = True    # True = 2 resends per code; or an int like 3

ACCOUNT_EMAIL_VERIFICATION_BY_CODE_ENABLED = True
# Security emails (apps/accounts/templates/account/email/*): password changed,
# set or reset, primary email changed, email removed, Google connected or
# disconnected. "Email added" is sent by apps.accounts itself.
ACCOUNT_EMAIL_NOTIFICATIONS = True
ACCOUNT_EMAIL_SUBJECT_PREFIX = "[Campus & Clubs] "
# Renders every allauth email with the design system (apps/accounts/adapters.py).
ACCOUNT_ADAPTER = "apps.accounts.adapters.AccountAdapter"
ACCOUNT_EMAIL_VERIFICATION_MAX_RESEND_COUNT = 5

ACCOUNT_LOGOUT_ON_PASSWORD_CHANGE = True
# POST accounts/reauthenticate/ (password) marks the session as recently
# authenticated for this many seconds. Turn REQUIRED on once the frontend
# shows the password prompt on a "reauthentication_required" error: then
# adding/removing emails, changing the primary one and (dis)connecting
# Google ask for the password again.
ACCOUNT_REAUTHENTICATION_TIMEOUT = 300
ACCOUNT_REAUTHENTICATION_REQUIRED = False
ACCOUNT_LOGIN_ON_PASSWORD_RESET = True

ACCOUNT_LOGIN_BY_CODE_ENABLED = True
ACCOUNT_LOGIN_BY_CODE_SUPPORTS_RESEND = True 
ACCOUNT_LOGIN_BY_CODE_TIMEOUT = 600 

ACCOUNT_PASSWORD_RESET_BY_CODE_ENABLED = True
ACCOUNT_PASSWORD_RESET_BY_CODE_TIMEOUT = 600

# Rate limits. allauth's defaults stay on (login, signup, failed logins,
# password reset, email changes, reauthentication); the accounts services
# apply them with services.auth.kit.consume_rate_limit. Counted in the cache,
# so prod (Redis) shares the counts across workers. These add two actions for
# the code endpoints. Never set this to False in prod.
ACCOUNT_RATE_LIMITS = {
    "confirm_code": "10/m/ip",          # entering a sign-in / email / reset code
    "resend_code": "3/m/ip,20/h/ip",    # asking for a new code
}

# Two-factor sign-in (allauth.mfa): an authenticator app (TOTP) plus
# one-time backup codes. Turned on from Password & Security
# (accounts/me/2fa/); the second sign-in step is accounts/2fa/authenticate/.
MFA_SUPPORTED_TYPES = ["totp", "recovery_codes"]
MFA_TOTP_ISSUER = "Campus & Clubs"
MFA_RECOVERY_CODE_COUNT = 10

SOCIALACCOUNT_ADAPTER = "apps.accounts.adapters.SocialAccountAdapter"
SOCIALACCOUNT_AUTO_SIGNUP = True


SOCIALACCOUNT_EMAIL_AUTHENTICATION = True
SOCIALACCOUNT_EMAIL_AUTHENTICATION_AUTO_CONNECT = True
SOCIALACCOUNT_EMAIL_VERIFICATION = "none"
# Cookie and Session configuration
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_HTTPONLY = False
CSRF_COOKIE_SAMESITE = "Lax"

SOCIALACCOUNT_PROVIDERS = {
    "google": {
        "APPS": [
            {
                "client_id": getenv("GOOGLE_CLIENT_ID"),
                "secret": getenv("GOOGLE_CLIENT_SECRET"),
                "key": "",
            }
        ],
        "SCOPES": [
            "email",
            "profile",
        ],
    }
}

# HEADLESS_FRONTEND_URLS is environment-specific (localhost vs prod domain) -> set in dev.py / prod.py

# --------------------------------------------------------------------------
# Email (shared knobs; EMAIL_BACKEND + provider-specific block set per-env)
# --------------------------------------------------------------------------

EMAIL_HOST = "smtp.gmail.com"
EMAIL_PORT = 587
EMAIL_HOST_USER = getenv("EMAIL_USER")
EMAIL_HOST_PASSWORD = getenv("EMAIL_APP_PASSWORD")
EMAIL_USE_TLS = True

# --------------------------------------------------------------------------
# Cloudinary / static / media
# --------------------------------------------------------------------------

cloudinary.config(
    cloud_name=getenv("CLOUDINARY_CLOUD_NAME", ""),
    api_key=getenv("CLOUDINARY_KEY", ""),
    api_secret=getenv("CLOUDINARY_SECRET", ""),
    secure=True,
)

STATIC_URL = "static/"
MEDIA_ROOT = BASE_DIR / "media"
MEDIA_URL = "/media/"

# --------------------------------------------------------------------------
# Password validation / i18n
# --------------------------------------------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# --------------------------------------------------------------------------
# App-specific (Campus & Clubs)
# --------------------------------------------------------------------------

# Design tokens for everything rendered server-side (emails today). Nested
# dict with the shape of core.design.DesignTokens().as_dict(); see
# docs/design-system.md. EMAIL_THEME (same shape) applies to emails only.
DESIGN_SYSTEM: dict = {}

ACTIVITY_TIMEOUT = int(getenv("ACTIVITY_TIMEOUT", 300))  # 5 minutes
HEARTBEAT_INTERVAL = int(getenv("HEARTBEAT_INTERVAL", 60))  # 1 minute

# --------------------------------------------------------------------------
# Celery
# --------------------------------------------------------------------------
# Broker = where tasks wait (a Redis list). Result backend = where return
# values go so the sender can read them. Both default to the local Redis from
# docker-compose.yml, on db 2 so they never mix with the cache (db 1).
# In prod set CELERY_BROKER_URL to the server's Redis, e.g.
#   redis://:<password>@127.0.0.1:6379/2
_REDIS_HOST = getenv("REDIS_HOST", "127.0.0.1")
_REDIS_PORT = getenv("REDIS_PORT", "6379")
CELERY_BROKER_URL = getenv("CELERY_BROKER_URL", f"redis://{_REDIS_HOST}:{_REDIS_PORT}/2")
CELERY_RESULT_BACKEND = getenv("CELERY_RESULT_BACKEND", CELERY_BROKER_URL)
CELERY_RESULT_EXPIRES = 60 * 60 * 24  # forget results after a day
CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
# Periodic jobs (run `celery -A core beat` next to the worker).
CELERY_BEAT_SCHEDULE = {
    # Counted post views: Redis -> PostViewDaily + PostStats (apps/posts/services/view_service.py).
    "posts-flush-views": {"task": "posts.flush_views", "schedule": 60.0},
    "posts-prune-view-rows": {"task": "posts.prune_view_rows", "schedule": 60.0 * 60 * 24},
}

# Post views: cooldown keys and the pending list (db 3, apart from cache and Celery).
POST_VIEWS_REDIS_URL = getenv("POST_VIEWS_REDIS_URL", f"redis://{_REDIS_HOST}:{_REDIS_PORT}/3")

# --------------------------------------------------------------------------
# Logging
# --------------------------------------------------------------------------

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "DEBUG",
    },
    "loggers": {
        # "PIL": {
        #     "level": "INFO",
        #     "handlers": ["console"],
        #     "propagate": False,
        # },
        "allauth": {
            "handlers": ["console"],
            "level": "DEBUG",
        },
        "allauth.socialaccount": {
            "handlers": ["console"],
            "level": "DEBUG",
        },
        "django.request": {
            "handlers": ["console"],
            "level": "DEBUG",
        },
    },
}
