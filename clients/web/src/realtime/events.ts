// realtime/events.ts
//
// THE single source of truth for every websocket event name and payload.
//
//   ClientEvent  = what the browser SENDS    (socket.send)
//   ServerEvent  = what the browser RECEIVES (useSocketEvent)
//
// Some names exist in both directions (e.g. "chat:typing"): we send our own
// typing state, and the server relays other people's typing state back to us.
// They are still two different events with two different payloads, so each
// direction gets its own entry here.

import type { ChatMe, ChatResponse, Message, MessageSendDTO, ReactionSummary } from "@/features/chat/http/chat.http";
import type { Notification, NotificationCounts } from "@/features/notifications/types";

/* ------------------------------------------------------------------ */
/* Client -> Server (SENT)                                             */
/* ------------------------------------------------------------------ */
export const ClientEvent = {
    /** A message the user just sent (REST still persists it; the socket copy is logged by the backend for now). */
    ChatMessage: "chat:message",
    /** "I started / stopped typing" in a chat. */
    ChatTyping: "chat:typing",
    /** "I have seen this chat up to message_id". Sent once when a DM is opened. */
    ChatSeen: "chat:seen",
    /** The notifications page was opened: clear the badge. */
    NotificationSeen: "notification:seen",
    /** Mark notices read: one id, several ids, or all. */
    NotificationRead: "notification:read",
    /** Posts the user has seen (batched by features/posts/views/view-tracker). */
    PostView: "post:view",
} as const;

export type ClientEventType = (typeof ClientEvent)[keyof typeof ClientEvent];

export type ClientEventPayloads = {
    [ClientEvent.ChatMessage]: { chat_id: string; data: MessageSendDTO };
    [ClientEvent.ChatTyping]: { chat_id: string; is_typing: boolean };
    [ClientEvent.ChatSeen]: { chat_id: string; message_id: string | null };
    [ClientEvent.NotificationSeen]: Record<string, never>;
    [ClientEvent.NotificationRead]: { id?: string; ids?: string[]; all?: true };
    [ClientEvent.PostView]: { items: PostViewItem[] };
};

/** Where a post was seen (backend posts.ViewSource). */
export type PostViewSource = "feed" | "profile" | "club" | "thread" | "search" | "chat" | "link" | "other";
export type PostViewItem = { id: string; source: PostViewSource };

/* ------------------------------------------------------------------ */
/* Server -> Client (RECEIVED)                                         */
/* ------------------------------------------------------------------ */
export const ServerEvent = {
    /** A chat was started (or a first message landed in a new DM). */
    ChatStart: "chat:start",
    /** A new message in one of my chats (also echoed back to the sender). */
    ChatMessage: "chat:message",
    /** Someone (maybe me on another tab) has seen a chat up to message_id. */
    ChatMessageSeen: "chat:message:seen",
    /** Someone else is typing / stopped typing. Never echoed to the typer. */
    ChatTyping: "chat:typing",
    /** A message changed without being edited (e.g. its media finished uploading). */
    ChatMessageUpdate: "chat:message:update",
    /** A message was edited. */
    ChatMessageEdit: "chat:message:edit",
    /** A message was deleted for everyone. */
    ChatMessageDelete: "chat:message:delete",
    /** I deleted a message for me (sent only to my own tabs). */
    ChatMessageHide: "chat:message:hide",
    /** A message was pinned / unpinned. */
    ChatMessagePin: "chat:message:pin",
    /** Reactions on a message changed. */
    ChatReaction: "chat:reaction",
    /** My own state for a chat changed (pin / mute / archive / unread / deleted), from another tab. */
    ChatUpdate: "chat:update",
    /** A member renamed the chat (null = back to member names). */
    ChatRename: "chat:rename",
    /** A group admin deleted the chat for everyone. */
    ChatDelete: "chat:delete",
    /** A new notification (likes, follows, ...). */
    NotificationCreated: "notification:created",
    /** A notification changed (a new actor joined, marked unread). */
    NotificationUpdated: "notification:updated",
    /** Notifications were marked read (ids, or all). */
    NotificationRead: "notification:read",
    /** Every notification was marked seen (badge cleared). */
    NotificationSeen: "notification:seen",
    /** A notification was deleted or withdrawn (unlike, cancelled request). */
    NotificationDeleted: "notification:deleted",
    /** Protocol-level error from the consumer. */
    Error: "error",
} as const;

export type ServerEventType = (typeof ServerEvent)[keyof typeof ServerEvent];

export type ChatStartEventData = {
    chat: ChatResponse;
    message: Message | null;
    created: boolean;
};

export type ChatMessageEventData = Message

export type ChatMessageSeenEventData = {
    chat_id: string;
    user_id: string;
    message_id: string | null;
    seen_at: string;
};

export type ChatMessageRefEventData = { chat_id: string; message_id: string };

export type ChatMessageDeleteEventData = ChatMessageRefEventData & { mode: "FOR_EVERYONE" | "FOR_ME" };

export type ChatMessagePinEventData = ChatMessageRefEventData & {
    is_pinned: boolean;
    pinned_at: string | null;
    pinned_by: string | null;
};

export type ChatReactionEventData = ChatMessageRefEventData & { reactions: ReactionSummary[] };

export type ChatUpdateEventData = { chat_id: string; me: Partial<ChatMe> };

export type ChatRenameEventData = { chat_id: string; name: string | null };

export type ChatDeleteEventData = { chat_id: string };

export type ChatTypingEventData = {
    chat_id: string;
    user_id: string;
    typer_name: string;
    is_typing: boolean;
};

/** Every notification event carries the recipient's fresh badge counts. */
export type NotificationItemEventData = { notification: Notification; counts: NotificationCounts };
export type NotificationCreatedEventData = NotificationItemEventData;
export type NotificationReadEventData = { ids?: string[]; all?: true; counts: NotificationCounts };
export type NotificationSeenEventData = { counts: NotificationCounts };
export type NotificationDeletedEventData = { id: string; counts: NotificationCounts };

export type ServerEventPayloads = {
    [ServerEvent.ChatStart]: ChatStartEventData;
    [ServerEvent.ChatMessage]: Message;
    [ServerEvent.ChatMessageSeen]: ChatMessageSeenEventData;
    [ServerEvent.ChatTyping]: ChatTypingEventData;
    [ServerEvent.ChatMessageUpdate]: Message;
    [ServerEvent.ChatMessageEdit]: Message;
    [ServerEvent.ChatMessageDelete]: ChatMessageDeleteEventData;
    [ServerEvent.ChatMessageHide]: ChatMessageDeleteEventData;
    [ServerEvent.ChatMessagePin]: ChatMessagePinEventData;
    [ServerEvent.ChatReaction]: ChatReactionEventData;
    [ServerEvent.ChatUpdate]: ChatUpdateEventData;
    [ServerEvent.ChatRename]: ChatRenameEventData;
    [ServerEvent.ChatDelete]: ChatDeleteEventData;
    [ServerEvent.NotificationCreated]: NotificationItemEventData;
    [ServerEvent.NotificationUpdated]: NotificationItemEventData;
    [ServerEvent.NotificationRead]: NotificationReadEventData;
    [ServerEvent.NotificationSeen]: NotificationSeenEventData;
    [ServerEvent.NotificationDeleted]: NotificationDeletedEventData;
    [ServerEvent.Error]: { detail?: string };
};
