from typing import TypedDict

from django.core.files.base import File

from apps.clubs.models import Club


class PostCreateAttrs(TypedDict, total=False):
    content: str | None
    media: list[File]
    media_ids: list[str]
    clubs: list[Club] | None
    reply_policy: str | None
    unit: int | None
