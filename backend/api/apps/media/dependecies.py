from django.conf import settings

from .storages.base import MediaStorage


def get_media_storage() -> MediaStorage:
    """The storage for ``settings.MEDIA_STORAGE_BACKEND``: "local" in dev,
    "cloudinary" in prod."""
    backend = getattr(settings, "MEDIA_STORAGE_BACKEND", "local")

    if backend == "cloudinary":
        from .storages.cloudinary import CloudinaryMediaStorage
        return CloudinaryMediaStorage()

    if backend == "local":
        from .storages.local import LocalMediaStorage
        return LocalMediaStorage()

    raise ValueError(f"Unsupported media storage backend: {backend!r}")
