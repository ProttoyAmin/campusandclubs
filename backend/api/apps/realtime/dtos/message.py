"""DTOs for messages, receipts, reactions, and message-history queries."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any, Optional, Sequence


@dataclass
class MessageAttachmentDTO:
    """Lightweight reference to an attachment that has already been
    persisted (either a Cloudinary URL or a Media-row id)."""

    file_url: str
    kind: str = "file"
    thumb_url: Optional[str] = None
    file_name: Optional[str] = None
    mime_type: Optional[str] = None
    size_bytes: Optional[int] = None
    width: Optional[int] = None
    height: Optional[int] = None
    duration_ms: Optional[int] = None
    media_id: Optional[uuid.UUID] = None


@dataclass
class MessageSendDTO:
    """Input for sending a message.

    ``files`` are raw uploads (multipart), stored through MediaService.
    ``media_ids`` reuse the sender's earlier ready uploads.
    ``client_msg_id`` makes retries safe: the same id never creates twice.
    ``is_encrypted`` / ``encryption``: reserved for end-to-end encryption.
    """

    content: str = ""
    reply_to: Optional[uuid.UUID] = None
    client_msg_id: Optional[uuid.UUID] = None
    files: Sequence[Any] = field(default_factory=list)
    media_ids: Sequence[uuid.UUID] = field(default_factory=list)
    is_encrypted: bool = False
    encryption: Optional[dict] = None
    # A post shared into the chat (shown as a post card). Set by
    # posts.ShareService, which checks the sender may see the post.
    shared_post: Optional[uuid.UUID] = None


@dataclass
class MessageEditDTO:
    message_id: uuid.UUID
    content: str
    encryption: Optional[dict] = None


@dataclass
class MessageDeleteDTO:
    message_id: uuid.UUID
    for_everyone: bool = False


@dataclass
class ReactionDTO:
    """Add an emoji reaction of mine, or remove one (``remove=True``).
    ``remove=True`` with no emoji clears all of my reactions on the message."""

    message_id: uuid.UUID
    emoji: Optional[str]
    remove: bool = False


@dataclass
class MessageListQueryDTO:
    """Inputs for the paginated message-history endpoint."""

    chat_id: uuid.UUID
    cursor: Optional[uuid.UUID] = None
    before: bool = True
    limit: int = 30
    #: Only messages of this kind (e.g. "media" for the chat's media page).
    kind: Optional[str] = None


@dataclass
class ReceiptDTO:
    chat_id: uuid.UUID
    message_id: Optional[uuid.UUID] = None  # None = the latest message in the chat
    status: str = "seen"
