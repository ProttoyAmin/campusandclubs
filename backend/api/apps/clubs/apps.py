from django.apps import AppConfig
from django.db.models.signals import post_migrate


def sync_permissions(sender, **kwargs):
    """Make the ClubPermission table match the permission registry."""
    from apps.clubs.models import ClubPermission
    from apps.clubs.permission_registry import REGISTRY

    for codename, definition in REGISTRY.items():
        ClubPermission.objects.update_or_create(
            codename=codename,
            defaults={"name": definition.label, "weight": definition.weight},
        )
    # Permissions removed from the registry are dropped (and unlinked from roles)
    ClubPermission.objects.exclude(codename__in=list(REGISTRY)).delete()


class ClubsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.clubs'

    def ready(self):
        post_migrate.connect(sync_permissions, sender=self)
        from apps.clubs import signals  # noqa: F401  (RoleAssignment mirror)
