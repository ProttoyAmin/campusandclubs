from cloudinary.utils import cloudinary_url
from typing import TYPE_CHECKING
from apps.media.models.enums import MediaRole, MediaStatus
from django.db import models
from django.db.models import Q
from cloudinary.models import CloudinaryField
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.conf import settings
from django.core.files.storage import FileSystemStorage

from core.ids import UUIDv7PrimaryKey


def staging_storage() -> FileSystemStorage:
    """Uploads waiting to be processed (see MediaService.stage). Always on the
    local disk, even in prod where the default storage is Cloudinary, so a
    Celery worker on the same machine/volume can read them."""
    return FileSystemStorage(location=getattr(settings, "MEDIA_STAGING_ROOT", settings.BASE_DIR / "storage" / "staging"))


if TYPE_CHECKING:
    from apps.accounts.models import User
    from apps.posts.models import Post
    from apps.clubs.models import Club

    from django.db.models.fields.related_descriptors import RelatedManager

# Create your models here.
class Media(models.Model):
    id = UUIDv7PrimaryKey()

    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
    )

    # Text, because targets mix UUID keys (users, posts, messages) and
    # integer keys (clubs). Always store str(target.pk).
    object_id = models.CharField(max_length=64)
    content_object = GenericForeignKey(
        "content_type",
        "object_id"
    )


    # file = CloudinaryField("media")
    # The storage backend's name for the file: the relative path on disk
    # (local) or the Cloudinary public_id. Set by MediaService, never uploaded
    # through the field itself. Long: local paths include user and target ids.
    file = models.FileField(upload_to="storage/media/", max_length=500)
    uploaded_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="uploaded_media",
        help_text="Who uploaded the file; lets people reuse their own uploads.",
    )
    original_file_name = models.CharField(
        max_length=255,
        blank=True
    )
    mime_type = models.CharField(max_length=100, blank=True)
    bytes = models.PositiveBigIntegerField(null=True, blank=True)

    role = models.CharField(
        max_length=20, choices=MediaRole.choices
    )

    position = models.PositiveIntegerField(default=0)

    public_id = models.CharField(max_length=255, null=True, blank=True)
    resource_type = models.CharField(max_length=20, blank=True)
    format = models.CharField(max_length=20, blank=True)
    version = models.PositiveBigIntegerField(null=True, blank=True)
    width = models.PositiveIntegerField(null=True, blank=True)
    height = models.PositiveIntegerField(null=True, blank=True)
    duration = models.FloatField(null=True, blank=True)

    # Long enough for local URLs (host + nested storage path) and Cloudinary
    # URLs with transformations; URLField's default of 200 is not.
    url = models.URLField(max_length=1000, null=True, blank=True)
    secure_url = models.URLField(max_length=1000, null=True, blank=True)
    playback_url = models.URLField(max_length=1000, null=True, blank=True)

    status = models.CharField(
        max_length=20,
        choices=MediaStatus.choices,
        default=MediaStatus.PENDING
    )
    staged_file = models.FileField(
        upload_to="media_staging/", storage=staging_storage, max_length=500, null=True, blank=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    last_error = models.TextField(blank=True)

    uploaded_at = models.DateTimeField(auto_now_add=True)
    removed_at = models.DateTimeField(null=True, blank=True)

    _raw = models.JSONField(null=True, blank=True)
    extra_metadata = models.JSONField(null=True, blank=True)

    class Meta:
        ordering = ["position"]
        indexes = [
            models.Index(fields=["content_type", "object_id"]),
            models.Index(fields=["status"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=~Q(status=MediaStatus.READY) | Q(public_id__isnull=False),
                name="ready_requires_public_id",
            )
        ]

    @property
    def storage_backend(self) -> str:
        """"local" or "cloudinary": which storage holds the file."""
        return (self.extra_metadata or {}).get("storage", "cloudinary")

    @property
    def delivery_url(self) -> str | None:
        """The URL to show: the stored secure URL once ready."""
        if self.status != MediaStatus.READY:
            return None
        return self.secure_url or self.url or None

    def build_url(self, **transformation) -> str | None:
        """Build a delivery URL on demand, e.g. media.build_url(width=300, height=300, crop="fill").
        Transformations only apply to Cloudinary; local files return their URL as is."""
        if self.status != MediaStatus.READY:
            return None
        if self.storage_backend != "cloudinary":
            return self.delivery_url
        url, _ = cloudinary_url(
            self.public_id,
            resource_type=self.resource_type,
            version=self.version,
            secure=True,
            fetch_format="auto",
            quality="auto",
            **transformation,
        )
        return url


    if TYPE_CHECKING:
        users: RelatedManager["User"]
        clubs: RelatedManager["Club"]
        posts: RelatedManager["Post"]


    def __str__(self):
        return f"{self.role} media ({self.status}) for {self.content_object}"