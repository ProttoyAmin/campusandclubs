"""Every query about users lives here: profile counts, discovery, emails.

The User model itself has no query helpers; services ask this repository.
"""
from __future__ import annotations

from typing import Any

from allauth.account.models import EmailAddress
from django.contrib.auth.models import AnonymousUser
from django.db.models import Count, IntegerField, Model, OuterRef, Q, QuerySet, Subquery, Value
from django.db.models.functions import Coalesce

from core.repositories import BaseRepository

from ..models import User


def _count(model: type[Model], fk: str, **filters: Any) -> Coalesce:
    """COUNT(*) of `model` rows pointing at the outer user through `fk`."""
    rows = (
        model._default_manager.filter(**{fk: OuterRef("pk")}, **filters)
        .order_by()
        .values(fk)
        .annotate(n=Count("pk"))
        .values("n")[:1]
    )
    return Coalesce(Subquery(rows, output_field=IntegerField()), Value(0))


class UserRepository(BaseRepository[User]):
    model = User

    def get_queryset(self) -> QuerySet[User]:
        return super().get_queryset().filter(deleted_at__isnull=True)

    def active(self) -> QuerySet[User]:
        """Accounts others can see: not banned, not deactivated by the owner."""
        return self.get_queryset().filter(is_active=True, deactivated_at__isnull=True)

    # ---- profile -------------------------------------------------------

    def with_profile_stats(self, queryset: QuerySet[User] | None = None) -> QuerySet[User]:
        """Annotate the counts the profile serializers show, in one query:
        follower_count, following_count, pending_requests_count,
        user_post_count, club_count."""
        from apps.clubs.models import Membership
        from apps.connections.models import Follow
        from apps.posts.models import Post

        queryset = queryset if queryset is not None else self.get_queryset()
        return queryset.annotate(
            # Disabled accounts are hidden from follow lists, so not counted either.
            follower_count=_count(Follow, "following", status="accepted",
                                  follower__deactivated_at__isnull=True),
            following_count=_count(Follow, "follower", status="accepted",
                                   following__deactivated_at__isnull=True),
            pending_requests_count=_count(Follow, "following", status="pending",
                                          follower__deactivated_at__isnull=True),
            user_post_count=_count(Post, "author", club__isnull=True, deleted_at__isnull=True, kind__in=["post", "quote"]),
            club_count=_count(Membership, "user", left_at__isnull=True),
        )

    def get_profile(self, **lookup: Any) -> User | None:
        return self.with_profile_stats().filter(**lookup).first()

    def update_profile(self, user: User, **fields: Any) -> User:
        for name, value in fields.items():
            setattr(user, name, value)
        if fields:
            user.save(update_fields=[*fields, "updated_at"])
        return user

    # ---- discovery -----------------------------------------------------

    def discoverable(self, viewer: User | AnonymousUser | None) -> QuerySet[User]:
        """Users the viewer may find in lists and search: active, not
        hidden from search, and no block either way."""
        queryset = self.active().exclude(preferences__show_in_search=False).select_related("preferences")
        if viewer is not None and viewer.is_authenticated:
            queryset = queryset.exclude(blocking_set__blocked=viewer).exclude(blocked_by_set__blocker=viewer)
        return queryset

    def search(self, query: str, viewer: User | AnonymousUser | None) -> QuerySet[User]:
        """By username or display name only, never by email: searching by email
        would tell anyone whether an address has an account."""
        return (
            self.discoverable(viewer)
            .filter(Q(username__icontains=query) | Q(name__icontains=query))
            .order_by("username")
        )

    # ---- account lifecycle ---------------------------------------------

    def owned_club_names(self, user: User) -> list[str]:
        """Clubs (not deleted) this user owns; they block account deletion."""
        from apps.clubs.models import Club
        return list(
            Club.objects.filter(owner=user, deleted_at__isnull=True).values_list("name", flat=True)
        )

    def delete_account(self, user: User) -> None:
        """Remove the user and their personal content.

        Personal: their own (non-club) posts, plus everything that CASCADEs
        from the user row (comments, likes, shares, follows, blocks,
        memberships, chat participation, reactions).
        Shared, kept with the user set to NULL and shown as "Unavailable
        account": chat messages, club posts, club events.
        """
        from apps.posts.models import Post
        Post.objects.filter(author=user, club__isnull=True).delete()
        user.delete()

    # ---- email addresses ----------------------------------------------

    def emails(self, user: User) -> QuerySet[EmailAddress]:
        return EmailAddress.objects.filter(user=user)
