from typing import Any, Literal
from django.db import models
from django.conf import settings
from django.utils.text import slugify

from apps.clubs.models import Club
from apps.clubs.models.enums import EventStatus

class Event(models.Model):

    club = models.ForeignKey(
        Club, on_delete=models.CASCADE, related_name='events')
    # SET_NULL: the event stays in the club after its creator deletes their account.
    creator = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='created_events')
    title = models.CharField(max_length=255)
    # Readable, shareable id, unique within the club: "spring-hackathon-2027".
    slug = models.SlugField(max_length=80, blank=True)
    description = models.TextField()
    location = models.CharField(max_length=255, blank=True, null=True)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    status = models.CharField(
        max_length=20, choices=EventStatus, default=EventStatus.UPCOMING)
    max_participants = models.PositiveIntegerField(blank=True, null=True)
    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL, related_name='club_events', blank=True)
    image = models.URLField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['start_time']
        indexes = [
            models.Index(fields=['club', 'start_time']),
            models.Index(fields=['status']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['club', 'slug'], name='unique_event_slug_per_club'),
        ]

    def __str__(self) -> str:
        return f"{self.title} - {self.club.name}"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self._unique_slug()
        super().save(*args, **kwargs)

    def _unique_slug(self) -> str:
        base = slugify(self.title)[:70].strip('-') or 'event'
        taken = set(
            Event.objects.filter(club_id=self.club_id, slug__startswith=base)
            .exclude(pk=self.pk).values_list('slug', flat=True)
        )
        slug, n = base, 2
        while slug in taken:
            slug, n = f"{base}-{n}", n + 1
        return slug

    @property
    def participant_count(self) -> int:
        return self.participants.count()

    @property
    def is_full(self) -> Any | Literal[False]:
        if self.max_participants:
            return self.participant_count >= self.max_participants
        return False
