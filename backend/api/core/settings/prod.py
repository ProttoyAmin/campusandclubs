from os import getenv

from .base import *  # noqa: F401,F403
from .database import database_from_url

DEBUG = False

FRONTEND_URL = getenv("FRONTEND_URL", "https://campusandclubs.com").rstrip("/")
BACKEND_DOMAIN = getenv("BACKEND_DOMAIN", "api.campusandclubs.com")
COOKIE_DOMAIN = getenv("COOKIE_DOMAIN", ".campusandclubs.com") or None

ALLOWED_HOSTS = [
    BACKEND_DOMAIN,
    *([h.strip() for h in getenv("ALLOWED_HOSTS", "").split(",") if h.strip()]),
]

CSRF_TRUSTED_ORIGINS = [
    FRONTEND_URL,
    f"https://{BACKEND_DOMAIN}",
    *([o.strip() for o in getenv("CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]),
]

CORS_ALLOWED_ORIGINS = [
    FRONTEND_URL,
    *([o.strip() for o in getenv("CORS_ALLOWED_ORIGINS", "").split(",") if o.strip()]),
]
CORS_ALLOW_ALL_ORIGINS = False
CORS_ALLOW_CREDENTIALS = True
CORS_EXPOSE_HEADERS = ["X-CSRFToken"]

# Cookie configurations
# When frontend & backend share a domain (e.g. domain.com & api.domain.com),
# COOKIE_DOMAIN=".domain.com" allows seamless cookie sharing with SameSite=Lax.
# For completely distinct root domains, set COOKIE_DOMAIN="" and COOKIE_SAMESITE="None".
SESSION_COOKIE_DOMAIN = COOKIE_DOMAIN
CSRF_COOKIE_DOMAIN = COOKIE_DOMAIN
SESSION_COOKIE_SAMESITE = getenv("COOKIE_SAMESITE", "Lax")
CSRF_COOKIE_SAMESITE = getenv("COOKIE_SAMESITE", "Lax")
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

SECURE_SSL_REDIRECT = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# The app runs behind a reverse proxy (Nginx), so REMOTE_ADDR is the proxy.
# allauth rate limits count per client IP; without this every visitor would
# share the proxy's IP and one busy minute would lock everyone out. It reads
# the client IP from X-Forwarded-For, trusting this many proxies. Use 2 if
# Cloudflare (or another proxy) sits in front of Nginx.
ALLAUTH_TRUSTED_PROXY_COUNT = int(getenv("TRUSTED_PROXY_COUNT", "1"))


DATABASES = {
    "default": database_from_url(
        getenv("PG_DATABASE_URL", ""),
        conn_max_age=int(getenv("DB_CONN_MAX_AGE", "60")),
        # Neon's "-pooler" host runs PgBouncer in transaction mode.
        disable_server_side_cursors=True,
    )
}

HEADLESS_FRONTEND_URLS = {
    "account_reset_password_from_key": f"{FRONTEND_URL}/@/auth/account/reset-password/{{key}}",
    "account_confirm_email": f"{FRONTEND_URL}/@/auth/account/verify-email/{{key}}",
    "account_signup": f"{FRONTEND_URL}/@/auth/sign-up",
    "socialaccount_login_error": f"{FRONTEND_URL}/@/auth/callback",
}

# Resend only sends to arbitrary recipients once the sending domain is
# verified — fine in prod, not fine for local testing (see dev.py).
EMAIL_BACKEND = "anymail.backends.resend.EmailBackend"
ANYMAIL = {
    k: v for k, v in {
        "RESEND_API_KEY": getenv("RESEND_API_KEY"),
        # Webhook signing secrets from the Resend dashboard (Webhooks -> your
        # endpoint -> Signing secret). Anymail rejects unsigned posts once set.
        #   tracking: https://<api>/api/v1/communications/anymail/resend/tracking/
        #   inbound:  https://<api>/api/v1/communications/anymail/resend/inbound/
        "RESEND_SIGNING_SECRET": getenv("RESEND_SIGNING_SECRET"),
        "RESEND_INBOUND_SECRET": getenv("RESEND_INBOUND_SECRET"),
        # Optional extra basic auth ("user:password") on the webhook URLs.
        "WEBHOOK_SECRET": getenv("ANYMAIL_WEBHOOK_SECRET"),
    }.items() if v
}
DEFAULT_FROM_EMAIL = "onboarding@resend.dev"

# How apps.communications sends (see apps/communications/delivery):
# "resend" | "console" | "smtp". Django's EMAIL_BACKEND above stays for allauth.
EMAIL_DELIVERY_STRATEGY = getenv("EMAIL_DELIVERY_STRATEGY", "resend")
# Send inline after the request commits (False) or through Celery's
# send_email_task / send_email_chunk_task (True). Turn on once a worker runs.
EMAIL_SEND_ASYNC = getenv("EMAIL_SEND_ASYNC", "False") == "True"

REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
    "DEFAULT_AUTHENTICATION_CLASSES": (
        # Sessions for the web app. For the mobile app add allauth's
        # "allauth.headless.contrib.rest_framework.authentication.JWTTokenAuthentication".
        "rest_framework.authentication.SessionAuthentication",
    ),
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "core.exceptions.api_exception_handler",
}


# --------------------------------------------------------------------------
# Caches / Channels / Redis
# --------------------------------------------------------------------------
from redis.maint_notifications import MaintNotificationsConfig
DISABLED_MAINT_NOTIFICATIONS = MaintNotificationsConfig(enabled=False)

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": f"redis://{getenv("REDIS_HOST", "127.0.0.1")}:{int(getenv("REDIS_PORT", 6379))}/1",
        "KEY_PREFIX": "myapp",
        "TIMEOUT": 300,                 # default 5 minutes
        "OPTIONS": {
            "maint_notifications_config" : DISABLED_MAINT_NOTIFICATIONS
        }
    }
}


CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {
            "hosts": [
                {
                    "host": getenv("REDIS_HOST", "127.0.0.1"),
                    "port": int(getenv("REDIS_PORT", 6379)),
                    "socket_keepalive": True,
                    "socket_connect_timeout": 5,
                    "socket_timeout": 30,
                    "retry_on_timeout": True,
                    "maint_notifications_config" : DISABLED_MAINT_NOTIFICATIONS
                }
            ],
            "capacity": 1500,
            "expiry": 10,
        },
    },
}



# --------------------------------------------------------------------------
# Storage / Media                           :TODO
# --------------------------------------------------------------------------
MEDIA_STORAGE_BACKEND = "cloudinary"

# Turn on once a Celery worker and broker run in prod: uploads are then staged
# on local disk (MEDIA_STAGING_ROOT) and stored on Cloudinary by the worker.
MEDIA_PROCESS_ASYNC = False
MEDIA_STAGING_ROOT = BASE_DIR / "storage" / "staging"
STORAGES = {
    "default": {
        "BACKEND": "cloudinary_storage.storage.MediaCloudinaryStorage",
    },
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}