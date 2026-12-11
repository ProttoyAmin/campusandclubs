from __future__ import annotations
from typing import Optional
import uuid
from dataclasses import dataclass


@dataclass
class ChatCreateDTO:
    """Start a one-to-one chat with another user (get-or-create)."""

    participant_id: uuid.UUID


@dataclass
class ChatActionDTO:
    """Generic accept/decline/leave/block action against a chat."""

    chat_id: uuid.UUID


@dataclass
class ChatStartDTO:
    """Get-or-create a DM or small group and immediately send a first message."""

    participant_ids: list[uuid.UUID]
    content: str
    name: Optional[str] = None


@dataclass
class GroupChatCreateDTO:
    """Create a named group chat. The actor is always an owner/admin."""

    name: str
    participant_ids: list[uuid.UUID]
    description: Optional[str] = None


@dataclass
class ChatMuteDTO:
    """Mute for ``hours`` hours, or until turned back on when ``hours`` is None.
    ``muted=False`` unmutes."""

    chat_id: uuid.UUID
    muted: bool = True
    hours: Optional[int] = None


@dataclass
class ChatFlagDTO:
    """Toggle a personal flag (pinned / archived / unread) on a chat."""

    chat_id: uuid.UUID
    value: bool
