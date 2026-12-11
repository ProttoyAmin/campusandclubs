from django.apps import AppConfig


class CommunicationsConfig(AppConfig):
    name = 'apps.communications'

    def ready(self) -> None:
        from . import signals  # noqa: F401  (connects the Anymail webhook receivers)
