from __future__ import annotations

from pathlib import PurePosixPath
from typing import Any

from cloudinary import uploader

from .base import MediaStorage, ResourceType, StoredMedia, Uploadable, resource_type_for

#: Videos above this go through Cloudinary's chunked upload.
LARGE_UPLOAD_BYTES = 20 * 1024 * 1024


class CloudinaryMediaStorage(MediaStorage):
    """Prod: files go to Cloudinary. ``path`` becomes folder + public_id."""

    name = "cloudinary"

    def save(self, file: Uploadable, *, path: str, content_type: str | None = None) -> StoredMedia:
        name = getattr(file, "name", "") or path
        kind = resource_type_for(content_type or getattr(file, "content_type", None), name)
        target = PurePosixPath(path)
        options: dict[str, Any] = {
            "folder": str(target.parent),
            "public_id": target.stem,  # the extension becomes `format`
            "resource_type": "video" if kind == "video" else "auto",
            "overwrite": False,
        }
        if hasattr(file, "seek"):
            file.seek(0)

        size = getattr(file, "size", None) or 0
        if kind == "video" and size > LARGE_UPLOAD_BYTES:
            result = uploader.upload_large(file, **options)
        else:
            result = uploader.upload(file, **options)
        return self._to_stored(result)

    def delete(self, public_id: str, *, resource_type: ResourceType = "image") -> None:
        uploader.destroy(public_id, resource_type=resource_type, invalidate=True)

    def _to_stored(self, result: dict[str, Any]) -> StoredMedia:
        kind: ResourceType = result.get("resource_type") or "raw"
        return StoredMedia(
            backend=self.name,
            public_id=result["public_id"],
            url=result.get("url") or result.get("secure_url", ""),
            secure_url=result.get("secure_url") or result.get("url", ""),
            resource_type=kind,
            format=result.get("format") or "",
            bytes=result.get("bytes"),
            version=result.get("version"),
            width=result.get("width"),
            height=result.get("height"),
            duration=result.get("duration"),
            playback_url=result.get("playback_url") if kind == "video" else None,
            raw=result,
        )
