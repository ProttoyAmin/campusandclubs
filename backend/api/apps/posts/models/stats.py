from django.conf import settings
from django.db import models

from core.ids import UUIDv7PrimaryKey

from .enums import ShareChannel, ViewSource


class PostStats(models.Model):
    """
    Live counts for one post, kept apart from the Post row so a like or a
    view never locks the row the feed reads. Changed only through
    `apps.posts.services.counters` (F() increments); `recount_stats`
    rebuilds them from source.
    """

    post = models.OneToOneField('posts.Post', on_delete=models.CASCADE, primary_key=True, related_name='stats')
    reply_count = models.PositiveIntegerField(default=0)
    quote_count = models.PositiveIntegerField(default=0)
    repost_count = models.PositiveIntegerField(default=0)
    like_count = models.PositiveIntegerField(default=0)
    share_count = models.PositiveIntegerField(default=0)
    view_count = models.PositiveBigIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"stats {self.post_id}"


class PostShare(models.Model):
    """One share of a post (a log, not a toggle: sharing twice counts twice)."""

    id = UUIDv7PrimaryKey()
    post = models.ForeignKey('posts.Post', on_delete=models.CASCADE, related_name='shares')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='post_shares')
    channel = models.CharField(max_length=10, choices=ShareChannel.choices)
    chat = models.ForeignKey(
        'realtime.Chat', on_delete=models.SET_NULL, null=True, blank=True, related_name='post_shares')
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        indexes = [models.Index(fields=['post', 'created_at'])]


class PostViewDaily(models.Model):
    """
    Views of one post by one signed-in user on one day. `views` counts
    every counted view that day (X-style impressions, after a short
    cooldown); the row itself is one unique viewer. Written in batches by
    the view flush task, never by a request. Raw rows are kept 90 days;
    analytics read the daily rollups.
    """

    id = models.BigAutoField(primary_key=True)
    post = models.ForeignKey('posts.Post', on_delete=models.CASCADE, related_name='daily_views')
    viewer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='post_views')
    day = models.DateField()
    views = models.PositiveIntegerField(default=0)
    # Where the first view that day came from; later sources add to `sources`.
    source = models.CharField(max_length=10, choices=ViewSource.choices, default=ViewSource.OTHER)
    sources = models.JSONField(default=dict, blank=True)
    # Did the viewer follow the author at the time? (followers vs new reach)
    is_follower = models.BooleanField(default=False)
    is_author = models.BooleanField(default=False)
    first_seen_at = models.DateTimeField()
    last_seen_at = models.DateTimeField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=['post', 'viewer', 'day'], name='post_view_daily_unique')]
        indexes = [models.Index(fields=['post', 'day']), models.Index(fields=['day'])]
