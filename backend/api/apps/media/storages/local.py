from __future__ import annotations

import logging

from django.core.files.storage import default_storage

from .base import MediaStorage, ResourceType, StoredMedia, Uploadable, extension_of, resource_type_for

logger = logging.getLogger(__name__)


class LocalMediaStorage(MediaStorage):
    """Dev: files go to Django's default storage (``storage/`` in dev settings),
    served by ``static()`` at MEDIA_URL."""

    name = "local"

    def save(self, file: Uploadable, *, path: str, content_type: str | None = None) -> StoredMedia:
        name = getattr(file, "name", "") or path
        kind = resource_type_for(content_type or getattr(file, "content_type", None), name)
        if hasattr(file, "seek"):
            file.seek(0)

        saved = default_storage.save(path, file)  # may add a suffix if taken
        url = default_storage.url(saved)
        width, height = self._image_size(saved) if kind == "image" else (None, None)
        logger.info("Saved media locally at %s", saved)

        return StoredMedia(
            backend=self.name,
            public_id=saved,
            url=url,
            secure_url=url,
            resource_type=kind,
            format=extension_of(saved),
            bytes=default_storage.size(saved),
            width=width,
            height=height,
            raw={"name": saved, "url": url},
        )

    def delete(self, public_id: str, *, resource_type: ResourceType = "image") -> None:
        default_storage.delete(public_id)

    @staticmethod
    def _image_size(name: str) -> tuple[int | None, int | None]:
        try:
            from PIL import Image
        except ImportError:  # Pillow is optional here
            return None, None
        try:
            with default_storage.open(name, "rb") as fh, Image.open(fh) as img:
                return img.width, img.height
        except Exception:  # not an image Pillow can read; size is optional
            return None, None
