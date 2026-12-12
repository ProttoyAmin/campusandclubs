from django.contrib.contenttypes.fields import GenericRelation
from typing import TYPE_CHECKING
from django.db import models
from django.contrib.auth.models import AbstractUser

from core.ids import UUIDv7PrimaryKey

from .enums import (
    UserStatus, Gender
)


if TYPE_CHECKING:
    from apps.posts.models import Post
    from apps.clubs.models import Club, Event
    from django.db.models.fields.related_descriptors import RelatedManager
    from apps.institutes.models import InstituteAffiliate
    from apps.media.models import Media
    from allauth.account.models import EmailAddress
    from .user_preference import UserPreference
    from apps.clubs.models import Membership
    from apps.realtime.models import Chat
    from apps.connections.models import Follow


class User(AbstractUser):

    EMAIL_PREFERENCE_CHOICES = [
        ('email', 'Personal Email'),
        ('professional_email', 'Professional Email'),
    ]

    id = UUIDv7PrimaryKey()
    name = models.CharField(max_length=150, blank=True,
                            null=True, default=None)
    # One display name (`name`) replaces AbstractUser's first/last name.
    first_name = None
    last_name = None
    professional_email = models.EmailField(
        unique=True, blank=True, null=True, default=None)
    last_active = models.DateTimeField(null=True, blank=True)
    profile_picture = models.ImageField(
        upload_to='images/profile-pictures/',
        null=True,
        blank=True,
        default=None
    )
    avatar = models.URLField(blank=True, null=True)

    # GENERIC RELATION FIELDS

    media = GenericRelation(
        'media.Media', related_query_name='users')      # type: ignore

    bio = models.TextField(blank=True, null=True)
    gender = models.CharField(
        max_length=20, choices=Gender, blank=True, null=True)
    location = models.CharField(max_length=255, blank=True, null=True)
    website = models.URLField(blank=True, null=True)
    date_of_birth = models.DateField(blank=True, null=True)

    preferred_email = models.CharField(
        max_length=20,
        choices=EMAIL_PREFERENCE_CHOICES,
        default='email',
        help_text="Which email address to use for notifications"
    )
    status = models.CharField(
        max_length=10,
        choices=UserStatus,
        default=UserStatus.AWAY,
        help_text="User's current online status"
    )
    is_status_manual = models.BooleanField(
        default=False,
        help_text="Whether the status was set manually by the user"
    )
    is_private = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    # Set while the owner has deactivated (temporarily disabled) the account:
    # hidden from everyone, cleared the next time they sign in.
    deactivated_at = models.DateTimeField(null=True, blank=True)

    USERNAME_FIELD = 'username'

    class Meta:  # type:ignore
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['username']),
            models.Index(fields=['email']),
        ]

    if TYPE_CHECKING:
        posts: RelatedManager["Club"]
        events: RelatedManager["Event"]
        memberships: RelatedManager["Membership"]
        affiliations: RelatedManager["InstituteAffiliate"]
        media: RelatedManager["Media"]
        emailaddress_set: RelatedManager["EmailAddress"]
        preferences: RelatedManager["UserPreference"]
        chats: RelatedManager["Chat"]
        followers: RelatedManager["Follow"]
        following: RelatedManager["Follow"]

    # Keep this model to fields and field-level helpers. Anything that needs a
    # query (counts, follows, blocks, club roles) lives in a repository or a
    # policy: UserRepository.with_profile_stats(), UserPolicy, the clubs and
    # connections apps.

    def __str__(self):
        return f'{self.username} - {self.id}'

    def get_full_name(self):
        """Return the full name of the user"""
        return (self.name or "").strip() or self.username

    def get_notification_email(self):
        """The address notifications go to, following the user's preference."""
        if self.preferred_email == 'professional_email' and self.professional_email:
            return self.professional_email
        return self.email
