from __future__ import annotations


from django.db import models



PERMISSIONS_LIST: list[tuple[str, str]] = [
    ("create_event", "Can create event"),
    ("manage_applications", "Can manage applications"),
    ("manage_posts", "Can manage posts"),
    ("manage_members", "Can manage members"),
    ("manage_roles", "Can manage roles"),
    ("manage_club", "Can manage club"),
    ("manage_settings", "Can manage settings")
]


class PermissionCodename(models.TextChoices):



    CREATE_FORMS = "create_forms", "Can create forms"
    CREATE_EVENT = "create_event", "Can create event"
    CREATE_INVITES = "create_invites", "Can create invites"
    CREATE_APPLICATIONS = "create_applications", "Can create applications"
    



    MANAGE_APPLICATIONS = "manage_applications", "Can manage applications"
    MANAGE_INVITES = "manage_invites", "Can manage invites"
    MANAGE_POSTS = "manage_posts", "Can manage posts"
    MANAGE_MEMBERS = "manage_members", "Can manage members"
    MANAGE_ROLES = "manage_roles", "Can manage roles"
    MANAGE_CLUBS = "manage_club", "Can manage club"
    MANAGE_SETTINGS = "manage_settings", "Can manage settings"


class ClubPermission(models.Model):

    name = models.CharField(max_length=255)

    codename = models.CharField(
        max_length=100,
        help_text="Strictly typed permission codename",
        choices=PermissionCodename.choices
    )

    class Meta:
        verbose_name = "Club Permission"
        verbose_name_plural = "Club Permissions"

    def __str__(self) -> str:
        return self.codename