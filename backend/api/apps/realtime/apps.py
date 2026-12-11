from django.apps import AppConfig


class RealtimeConfig(AppConfig):
    name = 'apps.realtime'

    def ready(self):
        from . import receivers  # noqa: F401  (connects signal receivers)
