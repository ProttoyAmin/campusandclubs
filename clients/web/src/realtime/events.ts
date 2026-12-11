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

import type { UserMinimal } from "@campus/api";
import type { ChatMe, ChatResponse, Message, MessageSendDTO, ReactionSummary } from "@/features/chat/http/chat.http";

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
} as const;

export type ClientEventType = (typeof ClientEvent)[keyof typeof ClientEvent];

export type ClientEventPayloads = {
    [ClientEvent.ChatMessage]: { chat_id: string; data: MessageSendDTO };
    [ClientEvent.ChatTyping]: { chat_id: string; is_typing: boolean };
    [ClientEvent.ChatSeen]: { chat_id: string; message_id: string | null };
};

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
    /** A new notification (likes, follows, ...). */
    NotificationCreated: "notification:created",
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

export type ChatTypingEventData = {
    chat_id: string;
    user_id: string;
    typer_name: string;
    is_typing: boolean;
};

export type NotificationCreatedEventData = {
    content?: string;
    actor?: UserMinimal & { avatar?: string | null };
    [key: string]: unknown;
};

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
    [ServerEvent.NotificationCreated]: NotificationCreatedEventData;
    [ServerEvent.Error]: { detail?: string };
};
