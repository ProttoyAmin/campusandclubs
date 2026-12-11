from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.accounts'

    def ready(self):
        # Not wrapped in try/except: if the handlers can't load, sign-in
        # tracking would silently stop, so fail loudly instead.
        from . import signals  # noqa: F401
