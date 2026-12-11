"""Data Transfer Objects for the realtime app: typed inputs from views and
socket handlers into services."""
from .chat import (
    ChatCreateDTO,
    ChatStartDTO,
    GroupChatCreateDTO,
    ChatActionDTO,
    ChatMuteDTO,
    ChatFlagDTO,
)
from .message import (
    MessageSendDTO,
    MessageEditDTO,
    MessageDeleteDTO,
    MessageAttachmentDTO,
    ReactionDTO,
    MessageListQueryDTO,
    ReceiptDTO,
)

__all__ = [
    "ChatActionDTO",
    "ChatCreateDTO",
    "ChatStartDTO",
    "ChatMuteDTO",
    "ChatFlagDTO",
    "GroupChatCreateDTO",
    "MessageAttachmentDTO",
    "MessageEditDTO",
    "MessageDeleteDTO",
    "MessageListQueryDTO",
    "MessageSendDTO",
    "ReactionDTO",
    "ReceiptDTO",
]
