"""
Uploads, in three steps that work the same in dev and prod:

    1. validate   size and type (``validate_file``)
    2. store      save the bytes with the configured storage backend
                  (local disk in dev, Cloudinary in prod; see dependecies.py)
    3. attach     a ``Media`` row on the target (post, club, user) holding a
                  copy of the stored file's fields (public_id, secure_url, ...)

Synchronous by default. With ``settings.MEDIA_PROCESS_ASYNC = True`` step 2
moves to Celery: the request only *stages* the file on local disk and creates
PENDING rows, and ``apps.media.tasks.process_media_task`` stores it later and
marks the rows READY (or FAILED, with ``last_error``). Callers don't change.

Files are never deleted on replace or remove: rows are soft-removed and the
bytes stay, so people can pick a previous upload again (``reuse``).
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Iterable, Optional, Sequence
from uuid import UUID, uuid4

from django.conf import settings
from django.contrib.contenttypes.models import ContentType
from rest_framework.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile
from django.db import transaction
from django.db.models import Max, Model
from django.utils import timezone
from django.utils.text import get_valid_filename, slugify

from apps.accounts.models.user import User
from apps.clubs.models import Club
from apps.media.constants import ACCEPTED_CONTENT_TYPES, MAX_MEDIA_SIZE
from apps.media.dependecies import get_media_storage
from apps.media.dtos.media_upload_dto import MediaUploaDTO
from apps.media.models import Media
from apps.media.models.enums import MediaRole, MediaStatus
from apps.media.storages.base import MediaStorage, StoredMedia
from apps.posts.models import Post
from core.services import BaseService

from ..repositories import MediaRepository
from django.core.exceptions import ValidationError as DjangoValidationError

logger = logging.getLogger(__name__)

TARGET_TYPE_MAP: dict[str, type[Model]] = {
    "club": Club,
    "user": User,
    "post": Post,
}


def process_async() -> bool:
    """Hand storing to Celery? Off unless MEDIA_PROCESS_ASYNC is set."""
    return bool(getattr(settings, "MEDIA_PROCESS_ASYNC", False))


class MediaService(BaseService[Media, MediaRepository]):
    repository_class = MediaRepository

    def __init__(
        self,
        actor: Optional[User] = None,
        repository: Optional[MediaRepository] = None,
        storage: Optional[MediaStorage] = None,
    ) -> None:
        super().__init__(actor, repository)
        self.storage = storage or get_media_storage()

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #
    def upload(
        self,
        file: UploadedFile,
        *,
        targets: Model | Sequence[Model],
        role: MediaRole | str,
    ) -> list[Media]:
        """Upload one file and attach it to every target (one row each, one
        stored file). A post sent to three clubs stores its image once."""
        return self.upload_many([file], targets=targets, role=role)

    def upload_many(
        self,
        files: Iterable[UploadedFile],
        *,
        targets: Model | Sequence[Model],
        role: MediaRole | str,
    ) -> list[Media]:
        """Upload several files, in order, to every target. Returns the rows
        (READY when synchronous, PENDING when Celery will finish them)."""
        files = [f for f in files if f]
        targets = self._as_list(targets)
        for file in files:
            self.validate_file(file)
        if not files or not targets:
            return []

        created: list[Media] = []
        positions = {self._key(t): self._next_position(t, role)
                     for t in targets}
        for index, file in enumerate(files):
            path = self.storage_path(file.name or "file", targets[0])
            if process_async():
                rows = self._stage(file, targets=targets,
                                   role=role, positions=positions, offset=index)
            else:
                stored = self._store(file, path=path)
                rows = [
                    self._attach(stored, target=t, role=role, original_name=file.name or "",
                                 mime_type=file.content_type or "", position=positions[self._key(t)] + index)
                    for t in targets
                ]
            created.extend(rows)

        if process_async():
            self._dispatch(
                {m.staged_file.name for m in created if m.staged_file})
        return created

    def reuse(
        self,
        media_ids: Iterable[UUID | int | str],
        *,
        targets: Model | Sequence[Model],
        role: MediaRole | str,
    ) -> list[Media]:
        """Attach files the actor uploaded before, without uploading again.
        Only the actor's own, ready media can be reused."""
        actor = self.require_actor()
        ids = list(media_ids)
        if not ids:
            return []
        sources = {str(m.pk): m for m in Media.objects.filter(
            pk__in=ids, uploaded_by=actor, status=MediaStatus.READY)}
        missing = [str(i) for i in ids if str(i) not in sources]
        if missing:
            raise ValidationError(
                {"media_ids": f"Unknown media: {', '.join(missing)}"})

        targets = self._as_list(targets)
        positions = {self._key(t): self._next_position(t, role)
                     for t in targets}
        created: list[Media] = []
        for index, media_id in enumerate(ids):
            source = sources[str(media_id)]
            for t in targets:
                created.append(self._copy(source, target=t, role=role,
                                          position=positions[self._key(t)] + index))
        return created

    def library(self, *, role: MediaRole | str | None = None):
        """The actor's own ready uploads, newest first, one row per stored file
        (for a "pick a previous upload" picker)."""
        actor = self.require_actor()
        qs = Media.objects.filter(uploaded_by=actor, status=MediaStatus.READY)
        if role:
            qs = qs.filter(role=role)
        # One per stored file: a post to three clubs made three rows.
        latest = qs.values("public_id").annotate(last=Max("id")).values("last")
        return Media.objects.filter(id__in=latest).order_by("-uploaded_at")

    def remove(self, media: Media) -> None:
        """Soft-remove the row. The stored file is kept for reuse."""
        self.repository.soft_remove(media)

    def remove_role(self, target: Model, role: MediaRole | str) -> int:
        """Soft-remove every live row of ``role`` on ``target`` (e.g. clear the
        club banner). Files are kept."""
        ct = ContentType.objects.get_for_model(target)
        return Media.objects.filter(
            content_type=ct, object_id=target.pk, role=role, removed_at__isnull=True,
        ).update(removed_at=timezone.now())

    # ---- POST /media/ (generic upload endpoint) ---------------------------
    def upload_media(self, dto: MediaUploaDTO) -> Media:
        self.require_actor()
        model = TARGET_TYPE_MAP.get(dto.target_type)
        if model is None:
            raise ValidationError({"target_type": "Unsupported target type."})
        if dto.role not in MediaRole.values:
            raise ValidationError({"role": "Role is not valid."})
        try:
            target = model.objects.filter(pk=dto.object_id).first()
        except (ValueError, TypeError, DjangoValidationError):
            target = None  # malformed id for this target's key type
        if target is None:
            raise ValidationError(
                {"object_id": f"No {dto.target_type} found with this id."})
        return self.upload(dto.file, targets=target, role=dto.role)[0]

    # ---- Celery entry point ------------------------------------------------
    def process_staged(self, staged_name: str) -> list[Media]:
        """Store a staged file once and complete every PENDING row waiting on
        it. Called by ``process_media_task`` (or inline when not async)."""
        rows = list(Media.objects.filter(
            staged_file=staged_name, status__in=[MediaStatus.PENDING, MediaStatus.FAILED]))
        if not rows:
            return []
        first = rows[0]
        Media.objects.filter(pk__in=[r.pk for r in rows]).update(
            status=MediaStatus.UPLOADING)
        try:
            with first.staged_file.open("rb") as fh:
                stored = self.storage.save(
                    fh, path=self._path_for_uploader(
                        first.original_file_name, first),
                    content_type=first.mime_type or None)
        except Exception as exc:  # noqa: BLE001 - recorded on the rows, retried by Celery
            logger.exception("Media upload failed for %s", staged_name)
            for row in rows:
                row.status = MediaStatus.FAILED
                row.attempts += 1
                row.last_error = str(exc)[:2000]
                row.save(update_fields=["status", "attempts", "last_error"])
            raise

        for row in rows:
            self._apply(row, stored)
            row.attempts += 1
            row.last_error = ""
            row.save()
        first.staged_file.storage.delete(staged_name)
        Media.objects.filter(
            pk__in=[r.pk for r in rows]).update(staged_file=None)
        # Let other apps react (e.g. chat re-sends a message once its files are ready).
        from apps.media.signals import media_ready
        media_ready.send(sender=Media, media=rows)
        return rows

    # ------------------------------------------------------------------ #
    # Validation and naming
    # ------------------------------------------------------------------ #
    def validate_file(self, file: UploadedFile) -> None:
        if file.size is not None and file.size > MAX_MEDIA_SIZE:
            raise ValidationError({
                "file": f"{file.name}: larger than {MAX_MEDIA_SIZE // (1024 * 1024)} MB."
            })
        if file.content_type not in ACCEPTED_CONTENT_TYPES:
            raise ValidationError(
                {"file": f"{file.name}: unsupported media type."})
        if not _content_matches(file):
            raise ValidationError(
                {"file": f"{file.name}: the file's contents don't match its type."})

    def storage_path(self, filename: str, target: Model) -> str:
        """users/<username>-<id>/uploads/<target type>/<target id>/<uuid>-<name>.<ext>"""
        return self._build_path(filename, self.actor, target._meta.model_name or "object", target.pk)

    def _path_for_uploader(self, filename: str, media: Media) -> str:
        return self._build_path(filename, media.uploaded_by, media.content_type.model, media.object_id)

    @staticmethod
    def _build_path(filename: str, uploader: Any, target_type: str, object_id: Any) -> str:
        username = slugify(getattr(uploader, "username", "") or "user")
        user_id = getattr(uploader, "pk", None) or "anonymous"
        original = Path(filename or "file").name
        extension = Path(original).suffix.lower()
        stem = get_valid_filename(Path(original).stem)[:80] or "file"
        return (
            f"users/{username}-{user_id}/uploads/"
            f"{target_type.lower()}/{object_id or 'unattached'}/"
            f"{uuid4().hex}-{stem}{extension}"
        )

    # ------------------------------------------------------------------ #
    # Steps
    # ------------------------------------------------------------------ #
    def _store(self, file: UploadedFile, *, path: str) -> StoredMedia:
        try:
            return self.storage.save(file, path=path, content_type=file.content_type)
        except Exception as exc:  # noqa: BLE001 - surfaced as a 400
            logger.exception("Media upload failed")
            raise ValidationError(
                {"file": f"Failed to upload {file.name}: {exc}"})

    def _attach(self, stored: StoredMedia, *, target: Model, role: str, original_name: str,
                mime_type: str, position: int) -> Media:
        media = Media(
            content_type=ContentType.objects.get_for_model(target),
            object_id=target.pk,
            role=role,
            position=position,
            original_file_name=original_name,
            mime_type=mime_type,
            uploaded_by=self._uploader(),
        )
        self._apply(media, stored)
        media.save()
        return media

    def _stage(self, file: UploadedFile, *, targets: list[Model], role: str,
               positions: dict, offset: int) -> list[Media]:
        """Async path: keep the bytes on local disk and create PENDING rows that
        all point at the same staged file."""
        first = Media(
            content_type=ContentType.objects.get_for_model(targets[0]),
            object_id=targets[0].pk, role=role,
            position=positions[self._key(targets[0])] + offset,
            original_file_name=file.name or "", mime_type=file.content_type or "",
            bytes=file.size, status=MediaStatus.PENDING, uploaded_by=self._uploader(),
        )
        first.staged_file.save(
            f"{uuid4().hex}{Path(file.name or '').suffix.lower()}", file, save=False)
        first.save()
        rows = [first]
        for t in targets[1:]:
            rows.append(Media.objects.create(
                content_type=ContentType.objects.get_for_model(t), object_id=t.pk, role=role,
                position=positions[self._key(t)] + offset,
                original_file_name=first.original_file_name, mime_type=first.mime_type,
                bytes=first.bytes, status=MediaStatus.PENDING, uploaded_by=first.uploaded_by,
                staged_file=first.staged_file.name,
            ))
        return rows

    def _dispatch(self, staged_names: set[str]) -> None:
        """Queue each staged file once the request's transaction commits."""
        from apps.media.tasks import process_media_task
        for name in staged_names:
            transaction.on_commit(
                lambda name=name: process_media_task.delay(name))

    def _copy(self, source: Media, *, target: Model, role: str, position: int) -> Media:
        """A new row on ``target`` pointing at ``source``'s stored file."""
        fields = {f: getattr(source, f) for f in _STORED_FIELDS}
        return Media.objects.create(
            content_type=ContentType.objects.get_for_model(target),
            object_id=target.pk, role=role, position=position,
            original_file_name=source.original_file_name, mime_type=source.mime_type,
            uploaded_by=source.uploaded_by, file=source.file.name,
            extra_metadata={**(source.extra_metadata or {}),
                            "reused_from": source.pk},
            **fields,
        )

    @staticmethod
    def _apply(media: Media, stored: StoredMedia) -> None:
        """Copy a stored file's fields onto a row and mark it READY."""
        media.file.name = stored.public_id
        media.public_id = stored.public_id
        media.url = stored.url
        media.secure_url = stored.secure_url
        media.playback_url = stored.playback_url
        media.resource_type = stored.resource_type
        media.format = stored.format
        media.bytes = stored.bytes if stored.bytes is not None else media.bytes
        media.version = stored.version
        media.width = stored.width
        media.height = stored.height
        media.duration = stored.duration
        media._raw = stored.raw
        media.extra_metadata = {
            **(media.extra_metadata or {}), "storage": stored.backend}
        media.status = MediaStatus.READY

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    def _uploader(self) -> User | None:
        actor = self.actor
        return actor if actor is not None and getattr(actor, "is_authenticated", False) else None

    @staticmethod
    def _as_list(targets: Model | Sequence[Model]) -> list[Model]:
        if isinstance(targets, Model):
            return [targets]
        return [t for t in targets if t is not None]

    @staticmethod
    def _key(target: Model) -> tuple[str, Any]:
        return (target._meta.label_lower, target.pk)

    @staticmethod
    def _next_position(target: Model, role: str) -> int:
        ct = ContentType.objects.get_for_model(target)
        last = Media.objects.filter(content_type=ct, object_id=target.pk, role=role).aggregate(
            Max("position"))["position__max"]
        return 0 if last is None else last + 1


#: Fields copied when a stored file is reused on another target.
_STORED_FIELDS = (
    "public_id", "url", "secure_url", "playback_url", "resource_type", "format",
    "bytes", "version", "width", "height", "duration", "status", "_raw",
)


#: Pillow's names for the image types in ACCEPTED_CONTENT_TYPES.
_IMAGE_FORMATS = {"image/jpeg": "JPEG", "image/png": "PNG",
                  "image/gif": "GIF", "image/webp": "WEBP"}


def _content_matches(file: UploadedFile) -> bool:
    """Check the bytes, not just the browser's Content-Type (which anyone can
    set). Images must open in Pillow as the declared format; videos must
    start with an MP4/MOV ``ftyp`` box or the WebM (EBML) signature."""
    content_type = file.content_type or ""
    try:
        if content_type in _IMAGE_FORMATS:
            from PIL import Image

            file.seek(0)
            with Image.open(file) as image:
                ok = image.format == _IMAGE_FORMATS[content_type]
                image.verify()
            return ok
        if content_type.startswith("video/"):
            file.seek(0)
            head = file.read(12)
            return head[4:8] == b"ftyp" or head[:4] == b"\x1a\x45\xdf\xa3"
        return False
    except Exception:  # noqa: BLE001 - unreadable or truncated file
        return False
    finally:
        file.seek(0)
