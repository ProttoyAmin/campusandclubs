"""Inbound socket events -> handler functions.

The consumer looks the frame ``type`` up here and awaits the handler with
``(consumer, content)``. Handlers parse the frame into a DTO and call a
service/repository (sync code wrapped with database_sync_to_async).

Add a domain (calls, live, ...) by writing ``handlers/<domain>.py`` with its
own ``HANDLERS`` dict and merging it below.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any, Awaitable, Callable

from . import chat, notifications, posts

if TYPE_CHECKING:
    from ..consumers import AppSocketConsumer

Handler = Callable[["AppSocketConsumer", dict[str, Any]], Awaitable[None]]

INBOUND_HANDLERS: dict[str, Handler] = {
    **chat.HANDLERS,
    **notifications.HANDLERS,
    **posts.HANDLERS,
    # **call.HANDLERS,   # later: call:offer / call:answer / call:ice / call:end
    # **live.HANDLERS,
}
