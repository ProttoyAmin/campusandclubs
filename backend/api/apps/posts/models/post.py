from django.conf import settings
from django.contrib.contenttypes.fields import GenericRelation
from django.db import models
from django.db.models import Q
from django.utils import timezone

from core.ids import UUIDv7PrimaryKey

from .enums import PostKind, ReplyPolicy


class Post(models.Model):
    """
    One row per post, reply, quote or repost (X / Threads style).

    - post:   a top-level post (`club` set = a club post).
    - reply:  answers `reply_to`; `root` is the top of the conversation and
              `depth` its level. Replies copy `club` from their root, so one
              club policy check covers the whole thread.
    - quote:  a new post with its own content that embeds `quote_of`.
    - repost: no content; re-shares `repost_of`. One per author per post.

    Counts live on PostStats (one row per post), never on this row.
    """

    id = UUIDv7PrimaryKey()
    # SET_NULL: club posts outlive a deleted author ("Unavailable account");
    # personal posts are deleted by UserRepository.delete_account().
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='posts')

    kind = models.CharField(max_length=10, choices=PostKind.choices, default=PostKind.POST)

    # Threads
    reply_to = models.ForeignKey(
        'self', on_delete=models.SET_NULL, null=True, blank=True, related_name='replies')
    root = models.ForeignKey(
        'self', on_delete=models.SET_NULL, null=True, blank=True, related_name='thread_posts')
    depth = models.PositiveSmallIntegerField(default=0)

    # References
    quote_of = models.ForeignKey(
        'self', on_delete=models.SET_NULL, null=True, blank=True, related_name='quotes')
    repost_of = models.ForeignKey(
        'self', on_delete=models.CASCADE, null=True, blank=True, related_name='reposts')

    club = models.ForeignKey(
        'clubs.Club', on_delete=models.CASCADE, related_name='posts', null=True, blank=True,
        help_text="Set on club posts and on every reply in their threads.",
    )
    # A club post can belong to one of the club's units (department, team).
    unit = models.ForeignKey(
        'clubs.ClubUnit', on_delete=models.SET_NULL, related_name='posts', null=True, blank=True,
        help_text="Optional unit of a club post; only on root posts.",
    )

    content = models.TextField(blank=True, default="")
    reply_policy = models.CharField(
        max_length=12, choices=ReplyPolicy.choices, default=ReplyPolicy.EVERYONE)

    media = GenericRelation('media.Media', related_query_name='posts')
    likes = GenericRelation('interactions.Like', related_query_name='posts')

    is_public = models.BooleanField(default=True)
    is_edited = models.BooleanField(default=False)
    is_pinned = models.BooleanField(default=False, help_text="Club root posts: pinned in the club.")

    edited_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    # Soft delete. `soft_delete()` keeps is_deleted and deleted_at in step.
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)
    # Set when someone other than the author removed the post (a club
    # moderator with posts.manage); the author is told the reason.
    deleted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='removed_posts')
    deletion_reason = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['author', 'kind', '-created_at']),
            models.Index(fields=['club', '-created_at']),
            models.Index(fields=['club', 'is_pinned', '-created_at']),
            models.Index(fields=['root', 'created_at']),
            models.Index(fields=['reply_to', 'created_at']),
            models.Index(fields=['is_public', '-created_at']),
            models.Index(fields=['deleted_at']),
        ]
        constraints = [
            # Replies are created with reply_to and root (PostService.reply);
            # they can lose them later when a parent is hard-deleted (account
            # deletion), and then show "replying to an unavailable post".
            models.CheckConstraint(
                name='post_only_replies_have_parent',
                condition=Q(kind=PostKind.REPLY) | Q(reply_to__isnull=True, root__isnull=True),
            ),
            models.CheckConstraint(
                name='post_only_quotes_quote',
                condition=Q(kind=PostKind.QUOTE) | Q(quote_of__isnull=True),
            ),
            models.CheckConstraint(
                name='post_repost_has_target',
                condition=(Q(kind=PostKind.REPOST, repost_of__isnull=False)
                           | ~Q(kind=PostKind.REPOST) & Q(repost_of__isnull=True)),
            ),
            models.UniqueConstraint(
                fields=['author', 'repost_of'], condition=Q(kind=PostKind.REPOST, is_deleted=False),
                name='post_one_repost_per_author',
            ),
        ]

    def __str__(self):
        who = self.author.username if self.author else 'deleted user'
        return f"{self.kind} by {who} ({self.id})"

    @property
    def is_club_post(self) -> bool:
        return self.club_id is not None

    @property
    def is_root(self) -> bool:
        return self.kind != PostKind.REPLY

    def soft_delete(self, *, by=None, reason: str | None = None):
        """Soft delete the post. `by`/`reason` record a moderator removal."""
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.deleted_by = by
        self.deletion_reason = reason
        self.save(update_fields=['is_deleted', 'deleted_at', 'deleted_by', 'deletion_reason', 'updated_at'])

    def restore(self):
        """Restore a soft-deleted post"""
        self.is_deleted = False
        self.deleted_at = None
        self.deleted_by = None
        self.deletion_reason = None
        self.save(update_fields=['is_deleted', 'deleted_at', 'deleted_by', 'deletion_reason', 'updated_at'])

    @property
    def removed_by_moderator(self) -> bool:
        return self.is_deleted and self.deleted_by_id is not None and self.deleted_by_id != self.author_id
