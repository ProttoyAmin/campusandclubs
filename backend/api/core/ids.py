"""
Primary key helpers.

Which kind of ID a model gets (see docs/database.md):

* UUID v7    public, high-volume rows (users, chats, messages, posts, ...)
* BigAuto    everything else (the project default, DEFAULT_AUTO_FIELD)
* slug/code  extra unique, readable field for things people share

UUID v7 starts with a millisecond timestamp, so new keys land at the end of
the B-tree index like an auto-increment would. That keeps inserts and
"newest first" reads fast on large tables, unlike random UUID v4.

Python 3.14 ships uuid.uuid7(); on 3.13 we build the same layout (RFC 9562)
ourselves so no extra package is needed.
"""

import os
import time
import uuid

from django.db import models

__all__ = ["uuid7", "UUIDv7PrimaryKey"]


def _uuid7_fallback() -> uuid.UUID:
    unix_ms = time.time_ns() // 1_000_000
    rand = int.from_bytes(os.urandom(10), "big")  # 80 random bits
    value = (unix_ms & ((1 << 48) - 1)) << 80    # 48-bit timestamp
    value |= 0x7 << 76                            # version 7
    value |= ((rand >> 68) & 0xFFF) << 64         # 12 random bits (rand_a)
    value |= 0b10 << 62                           # RFC 4122 variant
    value |= rand & ((1 << 62) - 1)               # 62 random bits (rand_b)
    return uuid.UUID(int=value)


uuid7 = getattr(uuid, "uuid7", _uuid7_fallback)


class UUIDv7PrimaryKey(models.UUIDField):
    """`id = UUIDv7PrimaryKey()` — a time-ordered UUID primary key."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("primary_key", True)
        kwargs.setdefault("default", uuid7)
        kwargs.setdefault("editable", False)
        super().__init__(*args, **kwargs)

    def deconstruct(self):
        name, _path, args, kwargs = super().deconstruct()
        for key in ("primary_key", "default", "editable"):
            kwargs.pop(key, None)
        return name, "core.ids.UUIDv7PrimaryKey", args, kwargs
