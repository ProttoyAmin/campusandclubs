# events.py
"""Every websocket event name, in one place.

Naming: "<domain>:<thing>[:<action>]". Domains share one socket per user:
chat now; call/live later (WebRTC signalling) plug into the same consumer
through handlers/ and the same publisher.
"""
import uuid


class WSEvent:
    """Names on the wire: inbound (client -> server) and outbound
    (server -> client) frame ``type`` values."""

    # ---- Chat: client -> server --------------------------------------
    CHAT_TYPING = "chat:typing"                  # {chat_id, is_typing}
    CHAT_SEEN = "chat:seen"                      # {chat_id, message_id}
    CHAT_MESSAGE = "chat:message"                # logged only; REST sends messages

    # ---- Chat: server -> client --------------------------------------
    CHAT_START = "chat:start"                    # {chat, message, created}
    # CHAT_MESSAGE (same name) -> a new Message
    CHAT_MESSAGE_NEW = "chat:message:new"
    CHAT_MESSAGE_UPDATE = "chat:message:update"  # Message (e.g. media finished processing)
    CHAT_MESSAGE_EDIT = "chat:message:edit"      # Message
    CHAT_MESSAGE_DELETE = "chat:message:delete"  # {chat_id, message_id, mode}
    CHAT_MESSAGE_HIDE = "chat:message:hide"      # {chat_id, message_id} to my own tabs (delete for me)
    CHAT_MESSAGE_PIN = "chat:message:pin"        # {chat_id, message_id, is_pinned, pinned_by, pinned_at}
    CHAT_MESSAGE_SEEN = "chat:message:seen"      # {chat_id, user_id, message_id, seen_at}
    CHAT_REACTION = "chat:reaction"              # {chat_id, message_id, reactions}
    CHAT_UPDATE = "chat:update"                  # my per-user chat state changed (pin/mute/archive/...)
    CHAT_RENAME = "chat:rename"                  # {chat_id, name} to every member
    CHAT_DELETE = "chat:delete"                  # {chat_id} group deleted for everyone
    CHAT_JOIN = "chat:join"
    CHAT_LEAVE = "chat:leave"

    # ---- Calls / live (reserved) -------------------------------------
    CALL_OFFER = "call:offer"
    CALL_ANSWER = "call:answer"
    CALL_ICE = "call:ice"
    CALL_END = "call:end"

    # ---- Feed ----------------------------------------------------------
    FEED_SUBSCRIBE = "feed:subscribe"
    FEED_UNSUBSCRIBE = "feed:unsubscribe"
    FEED_UPDATE = "feed:update"

    # ---- Notifications --------------------------------------------------
    NOTIFICATION = "notification:message"
    NOTIFICATION_CREATED = "notification:created"
    NOTIFICATION_UPDATED = "notification:updated"
    NOTIFICATION_DELETED = "notification:deleted"
    NOTIFICATION_SEEN = "notification:seen"
    NOTIFICATION_READ = "notification:read"

    # ---- Posts / presence -----------------------------------------------
    POST_LIKED = "post:liked"
    POST_VIEW = "post:view"                      # client -> server {items: [{id, source}]}
    PRESENCE_UPDATE = "presence:update"

    # ---- Protocol-level --------------------------------------------------
    ERROR = "error"


class ChannelsHandler:
    """Internal group_send routing keys. Channels turns "chat.message" into a
    call to ``consumer.chat_message``. The consumer forwards every key listed
    in ``OUTBOUND`` to the browser under its WSEvent name."""

    CHAT_START = "chat.start"
    CHAT_MESSAGE_NEW = "chat.message.new"
    CHAT_MESSAGE = "chat.message"
    CHAT_MESSAGE_UPDATE = "chat.message.update"
    CHAT_MESSAGE_EDIT = "chat.message.edit"
    CHAT_MESSAGE_DELETE = "chat.message.delete"
    CHAT_MESSAGE_HIDE = "chat.message.hide"
    CHAT_MESSAGE_PIN = "chat.message.pin"
    CHAT_TYPING = "chat.typing"
    CHAT_MESSAGE_SEEN = "chat.message.seen"
    CHAT_REACTION = "chat.reaction"
    CHAT_UPDATE = "chat.update"
    CHAT_RENAME = "chat.rename"
    CHAT_DELETE = "chat.delete"

    NOTIFICATION_CREATED = "notification.created"
    NOTIFICATION_UPDATED = "notification.updated"
    NOTIFICATION_READ = "notification.read"
    NOTIFICATION_SEEN = "notification.seen"
    NOTIFICATION_DELETED = "notification.deleted"

    POST_LIKED = "post.liked"


# group_send key -> outbound WSEvent name
OUTBOUND: dict[str, str] = {
    ChannelsHandler.CHAT_START: WSEvent.CHAT_START,
    ChannelsHandler.CHAT_MESSAGE_NEW: WSEvent.CHAT_START,
    ChannelsHandler.CHAT_MESSAGE: WSEvent.CHAT_MESSAGE,
    ChannelsHandler.CHAT_MESSAGE_UPDATE: WSEvent.CHAT_MESSAGE_UPDATE,
    ChannelsHandler.CHAT_MESSAGE_EDIT: WSEvent.CHAT_MESSAGE_EDIT,
    ChannelsHandler.CHAT_MESSAGE_DELETE: WSEvent.CHAT_MESSAGE_DELETE,
    ChannelsHandler.CHAT_MESSAGE_HIDE: WSEvent.CHAT_MESSAGE_HIDE,
    ChannelsHandler.CHAT_MESSAGE_PIN: WSEvent.CHAT_MESSAGE_PIN,
    ChannelsHandler.CHAT_TYPING: WSEvent.CHAT_TYPING,
    ChannelsHandler.CHAT_MESSAGE_SEEN: WSEvent.CHAT_MESSAGE_SEEN,
    ChannelsHandler.CHAT_REACTION: WSEvent.CHAT_REACTION,
    ChannelsHandler.CHAT_UPDATE: WSEvent.CHAT_UPDATE,
    ChannelsHandler.CHAT_RENAME: WSEvent.CHAT_RENAME,
    ChannelsHandler.CHAT_DELETE: WSEvent.CHAT_DELETE,
    ChannelsHandler.NOTIFICATION_CREATED: WSEvent.NOTIFICATION_CREATED,
    ChannelsHandler.NOTIFICATION_UPDATED: WSEvent.NOTIFICATION_UPDATED,
    ChannelsHandler.NOTIFICATION_READ: WSEvent.NOTIFICATION_READ,
    ChannelsHandler.NOTIFICATION_SEEN: WSEvent.NOTIFICATION_SEEN,
    ChannelsHandler.NOTIFICATION_DELETED: WSEvent.NOTIFICATION_DELETED,
}


def chat_group(chat_id: uuid.UUID | str) -> str:
    return f"chat_{chat_id}"

def feed_group(topic: str) -> str:
    return f"feed_{topic}"

def notification_group(user_id: uuid.UUID | str) -> str:
    """The per-user group every socket of that user joins."""
    return f"notifications_{user_id}"

# Clearer alias: the same per-user group carries chat events meant only for one user.
user_group = notification_group
