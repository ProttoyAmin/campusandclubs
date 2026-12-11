"""
Where uploaded files live. Two backends implement one contract:

    local.py       dev: Django's default storage (``storage/`` on disk)
    cloudinary.py  prod: Cloudinary

Pick one with ``settings.MEDIA_STORAGE_BACKEND`` (see ``dependecies.py``).
Both return a ``StoredMedia``; ``MediaService`` copies its fields onto the
``Media`` row, so the rest of the app never knows which backend was used.
"""
from __future__ import annotations

import mimetypes
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, BinaryIO, Literal, Union

from django.core.files import File

#: Anything a backend can read: an UploadedFile, a staged FieldFile, a File.
Uploadable = Union[File, BinaryIO]

ResourceType = Literal["image", "video", "raw"]


@dataclass
class StoredMedia:
    """One file after it was saved by a storage backend."""

    backend: str
    #: The backend's id for the file: the relative path on disk (local) or
    #: the Cloudinary public_id. Needed to delete it or build URLs.
    public_id: str
    url: str
    secure_url: str
    resource_type: ResourceType = "raw"
    format: str = ""
    bytes: int | None = None
    version: int | None = None
    width: int | None = None
    height: int | None = None
    duration: float | None = None
    playback_url: str | None = None
    #: The backend's full response, kept on Media._raw for debugging.
    raw: dict[str, Any] = field(default_factory=dict)


def resource_type_for(content_type: str | None, name: str = "") -> ResourceType:
    """image / video / raw from a MIME type (or the file name as a fallback)."""
    mime = content_type or mimetypes.guess_type(name)[0] or ""
    if mime.startswith("image/"):
        return "image"
    if mime.startswith("video/"):
        return "video"
    return "raw"


def extension_of(name: str) -> str:
    return Path(name).suffix.lstrip(".").lower()


class MediaStorage(ABC):
    #: Written to Media.extra_metadata["storage"].
    name: str = ""

    @abstractmethod
    def save(
        self,
        file: Uploadable,
        *,
        path: str,
        content_type: str | None = None,
    ) -> StoredMedia:
        """Save ``file`` at ``path`` (folder + unique file name, no backend
        prefix) and describe the result."""

    @abstractmethod
    def delete(self, public_id: str, *, resource_type: ResourceType = "image") -> None:
        """Remove a stored file. Not called on replace: old uploads are kept
        so people can reuse them."""
