from django.contrib.contenttypes.fields import GenericRelation
from typing import Any, TYPE_CHECKING


from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.clubs.models.enums import (
    ClubAccess,
    Visibility,
    ClubStatus,
    MembershipScope,
    JoinMode
)

from .club_category import Category


if TYPE_CHECKING:
    from apps.posts.models import Post
    from apps.media.models import Media
    from apps.clubs.models import Event, Membership, MembershipApplication, Role
    from django.db.models.fields.related_descriptors import RelatedManager
    from .club_preferences import ClubPreference


# Visibility -> allowed JoinMode values, and the default for each.
_ALLOWED_JOIN_MODES: dict[str, tuple[str, ...]] = {
    Visibility.PUBLIC: (ClubAccess.INSTANT, ClubAccess.APPLICATION),
    Visibility.PRIVATE: (ClubAccess.APPLICATION, ClubAccess.INVITE_ONLY),
    Visibility.SECRET: (ClubAccess.INVITE_ONLY,),
}

_ALLOWED_SCOPE: dict[str, tuple[str, ...]] = {
    MembershipScope.OPEN: (Visibility.PUBLIC, Visibility.PRIVATE),
    MembershipScope.EXCLUSIVE: (Visibility.PRIVATE, Visibility.SECRET),
    MembershipScope.INTRA: (Visibility.PUBLIC, Visibility.PRIVATE, Visibility.SECRET),
}


class Club(models.Model):

    name = models.CharField(max_length=100)

    origin = models.ForeignKey(
        "institutes.Institute",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="clubs",
        help_text="Null means local / global / cross-institute club",
    )

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="club_ownerships"
    )

    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="clubs",
        through="Membership",
        blank=True,
    )

    privacy = models.CharField(
        max_length=20, choices=Visibility.choices, default=Visibility.PUBLIC
    )

    join_mode = models.CharField(
        max_length=20,
        choices=JoinMode.choices,
        default=JoinMode.INSTANT,
        help_text="How users join. Constrained by `privacy` — see clean().",
    )

    access = models.CharField(
        max_length=20,
        choices=ClubAccess.choices,
        default=ClubAccess.INSTANT,
        help_text="How users join. Constrained by `privacy` — see clean().",
    )

    about = models.TextField(blank=True, null=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    avatar = models.URLField(blank=True, null=True)
    banner = models.URLField(blank=True, null=True)

    # generic relation fields
    media = GenericRelation('media.Media', related_query_name='clubs')

    status = models.CharField(
        max_length=20, choices=ClubStatus.choices, default=ClubStatus.ACTIVE
    )

    scope = models.CharField(
        max_length=20, choices=MembershipScope.choices, default=MembershipScope.OPEN
    )

    allow_public_posts = models.BooleanField(default=True)
    # enable_applications = models.BooleanField(default=False)

    rules = models.TextField(
        blank=True, null=True, default="", help_text="Club rules and guidelines"
    )

    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="clubs",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    active_since = models.DateTimeField(null=True, blank=True)
    archived_at = models.DateTimeField(null=True, blank=True)
    suspended_at = models.DateTimeField(null=True, blank=True)
    paused_at = models.DateTimeField(null=True, blank=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["name"]),
            models.Index(fields=["slug"]),
            models.Index(fields=["owner"]),
            models.Index(fields=["name", "origin"]),
            models.Index(fields=["privacy", "status"]),
            models.Index(fields=["scope", "status"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["name", "origin"], name="unique_club_per_institute"
            )
        ]

    if TYPE_CHECKING:
        posts: RelatedManager["Post"]
        roles: RelatedManager["Role"]
        events: RelatedManager["Event"]
        memberships: RelatedManager["Membership"]
        applications: RelatedManager["MembershipApplication"]
        preferences: RelatedManager["ClubPreference"]
        # Changed from preferences to preference
        preference: RelatedManager["ClubPreference"]

    def clean(self) -> None:
        allowed = _ALLOWED_JOIN_MODES.get(self.privacy, ())
        if self.access not in allowed:
            raise ValidationError(
                {
                    "access": (
                        f"'{self.access}' is not valid for a "
                        f"'{self.privacy}' club. Allowed: {', '.join(allowed)}."
                    )
                }
            )

        if not self.origin and self.scope != MembershipScope.OPEN:
            raise ValidationError(
                {
                    "scope": (
                        f"'{self.scope}' is not valid for a local club. "
                        f"Allowed: {MembershipScope.OPEN}."
                    )
                }
            )

    def save(self, *args: Any, **kwargs: Any) -> None:
        # An empty slug is (re)built here, e.g. on create or after a rename
        # (ClubCreateUpdateSerializer.update clears it).
        if not self.slug:
            self.slug = self._unique_slug()
        super().save(*args, **kwargs)

    def _unique_slug(self) -> str:
        """`<origin code or local>-<name>`, with -2, -3... on a clash.

        The `slug` column is unique, so two clubs can never share one; the
        suffix just avoids hitting that constraint for similar names.
        """
        from django.utils.text import slugify

        prefix = (self.origin.code if self.origin else "local").lower()
        name = slugify(self.name)[:90].strip("-") or "club"
        base = f"{slugify(prefix) or 'local'}-{name}"
        taken = set(
            Club.objects.filter(slug__startswith=base)
            .exclude(pk=self.pk)
            .values_list("slug", flat=True)
        )
        slug, n = base, 2
        while slug in taken:
            slug, n = f"{base}-{n}", n + 1
        return slug

    def __str__(self) -> str:
        return f"{self.name} ({self.origin})"

    # --- DB-touching methods removed from the model ---
    # These belong in ClubRepository / ClubService now, paired with ClubPolicy
    # for anything that needs an authorization check (e.g. get_all_roles_with_members
    # arguably shouldn't be callable by just anyone).
    #
    # @property
    # def total_members(self) -> int:
    #     return self.members.count()
    #
    # @property
    # def total_posts(self) -> int:
    #     return self.posts.filter(is_deleted=False).count()
    #
    # @property
    # def total_events(self) -> int:
    #     return self.events.count()
    #
    # def get_members_by_role(self, role_name):
    #     return self.members.filter(memberships__role__name__iexact=role_name).distinct()
    #
    # def get_all_roles_with_members(self):
    #     from collections import defaultdict
    #     from apps.clubs.models import Membership
    #     roles_members = defaultdict(list)
    #     memberships = Membership.objects.filter(club=self).select_related('role', 'user')
    #     for membership in memberships:
    #         role_name = membership.roles.name if membership.roles else "Member"
    #         roles_members[role_name].append(membership.user)
    #     return dict(roles_members)
