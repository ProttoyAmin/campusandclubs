// realtime/handlers/chat-cache.ts
//
// React Query cache updates for chat. Socket handlers and mutations both use
// these, so the UI updates without refetching for small changes.
//
// Cache keys (see features/chat/queries/keys.ts):
//   ["chats"]                      inbox list         ChatResponse[]
//   ["chats", "pending"]           message requests   ChatResponse[]
//   ["chats", "archived"]          archived chats     ChatResponse[]
//   ["chats", "unread"]            sidebar badge      UnreadTotals
//   ["chats", chatId]              chat detail        AxiosResponse<ChatResponse>
//   ["chats", chatId, "messages"]  history            InfiniteData<AxiosResponse<MessageListResponse>>
//                                  pages[0] = newest page; every page is newest-first.

import type { AxiosResponse } from "axios";
import type { InfiniteData, QueryClient } from "@tanstack/react-query";
import type {
    ChatMe,
    ChatResponse,
    Message,
    MessageListResponse,
} from "@/features/chat/http/chat.http";
import { chatKeys } from "@/features/chat/queries/keys";
import type { ChatMessageSeenEventData, ChatStartEventData } from "../events";

export { chatKeys };

const LIST_KEYS = [chatKeys.list(), chatKeys.pending(), chatKeys.archived()];

type ChatList = ChatResponse[] | undefined;
type MessagesPage = AxiosResponse<MessageListResponse>;
type MessagesCache = InfiniteData<MessagesPage, string | null> | undefined;
type DetailCache = AxiosResponse<ChatResponse> | undefined;

const SEEN = "seen";

/* ------------------------------------------------------------------ */
/* Low-level helpers                                                   */
/* ------------------------------------------------------------------ */

/** Run `fn` on every cached message of a chat. Return null to remove it. */
export function mapMessages(qc: QueryClient, chatId: string, fn: (m: Message) => Message | null) {
    qc.setQueryData<MessagesCache>(chatKeys.messages(chatId), (old) => {
        if (!old?.pages) return old;
        let changed = false;
        const pages = old.pages.map((page) => {
            const list = page?.data?.data;
            if (!list) return page;
            const next: Message[] = [];
            for (const m of list) {
                const r = fn(m);
                if (r !== m) changed = true;
                if (r) next.push(r);
            }
            return { ...page, data: { ...page.data, data: next } };
        });
        return changed ? { ...old, pages } : old;
    });
}

export function getCachedMessages(qc: QueryClient, chatId: string): Message[] {
    const data = qc.getQueryData<MessagesCache>(chatKeys.messages(chatId));
    return data?.pages.flatMap((p) => p?.data?.data ?? []) ?? [];
}

/** Update a chat wherever it is cached (lists + detail). */
export function patchChat(qc: QueryClient, chatId: string, fn: (c: ChatResponse) => ChatResponse) {
    for (const key of LIST_KEYS) {
        qc.setQueryData<ChatList>(key, (old) =>
            Array.isArray(old) ? old.map((c) => (c.id === chatId ? fn(c) : c)) : old,
        );
    }
    qc.setQueryData<DetailCache>(chatKeys.detail(chatId), (old) =>
        old?.data ? { ...old, data: fn(old.data) } : old,
    );
}

export function findCachedChat(qc: QueryClient, chatId: string): ChatResponse | undefined {
    for (const key of LIST_KEYS) {
        const hit = qc.getQueryData<ChatList>(key)?.find?.((c) => c.id === chatId);
        if (hit) return hit;
    }
    return qc.getQueryData<DetailCache>(chatKeys.detail(chatId))?.data;
}

export function invalidateChatLists(qc: QueryClient) {
    for (const key of [...LIST_KEYS, chatKeys.unread()]) {
        qc.invalidateQueries({ queryKey: key, exact: true });
    }
}

export function refreshUnread(qc: QueryClient) {
    qc.invalidateQueries({ queryKey: chatKeys.unread(), exact: true });
}

/* ------------------------------------------------------------------ */
/* Messages                                                            */
/* ------------------------------------------------------------------ */

type UpsertOptions = {
    currentUserId?: string;
    /** Keep cached receipts/seen state (edits & updates don't change them). */
    keepReceipts?: boolean;
    /** Don't move the chat in the inbox (e.g. edits). */
    skipInbox?: boolean;
};

/**
 * Add or replace a message. Matches by id, or by client_msg_id so the
 * optimistic "sending" copy is replaced by the real one.
 */
export function upsertMessage(qc: QueryClient, message: Message, opts: UpsertOptions = {}) {
    const chatId = String(message.chat);
    const mine = !!opts.currentUserId && message.sender?.id === opts.currentUserId;
    const incoming: Message = mine ? { ...message, has_user_seen: true } : message;

    if (incoming.client_msg_id) outboxRemove(qc, chatId, incoming.client_msg_id);

    const key = chatKeys.messages(chatId);
    const cache = qc.getQueryData<MessagesCache>(key);
    if (cache?.pages?.length) {
        let found = false;
        mapMessages(qc, chatId, (m) => {
            const same = m.id === incoming.id || (!!incoming.client_msg_id && m.client_msg_id === incoming.client_msg_id);
            if (!same) return m;
            found = true;
            const merged: Message = { ...m, ...incoming, _local: undefined };
            if (opts.keepReceipts) {
                merged.statuses = m.statuses;
                merged.has_user_seen = m.has_user_seen || incoming.has_user_seen;
            }
            return merged;
        });
        if (!found) {
            qc.setQueryData<MessagesCache>(key, (old) => {
                if (!old?.pages?.length) return old;
                const [first, ...rest] = old.pages;
                const list = first?.data?.data ?? [];
                return { ...old, pages: [{ ...first, data: { ...first.data, data: [incoming, ...list] } }, ...rest] };
            });
        }
    }

    if (!opts.skipInbox) bumpChatInList(qc, chatId, incoming);
}

/** Put the message on the chat as last_message and move the chat to the top. */
function bumpChatInList(qc: QueryClient, chatId: string, message: Message) {
    const list = qc.getQueryData<ChatList>(chatKeys.list());
    const existing = list?.find?.((c) => c.id === chatId);

    if (!existing) {
        // Not in my inbox yet (new chat, request, archived, deleted-for-me): refetch lists.
        invalidateChatLists(qc);
        return;
    }

    const prev = existing.last_message;
    const isNewer = !prev || prev.id === message.id || prev.created_at <= message.created_at;
    if (!isNewer) return;

    const last_message =
        prev?.id === message.id ? { ...prev, ...message, has_user_seen: prev.has_user_seen || message.has_user_seen } : message;
    const unread = message.has_user_seen ? existing.unread_count ?? 0 : (existing.unread_count ?? 0) + (prev?.id === message.id ? 0 : 1);

    qc.setQueryData<ChatList>(chatKeys.list(), (old) => {
        if (!Array.isArray(old)) return old;
        const updated = { ...existing, last_message, last_message_at: message.created_at, unread_count: unread };
        const others = old.filter((c) => c.id !== chatId);
        // pinned chats stay on top
        const pinned = others.filter((c) => c.me?.is_pinned);
        const rest = others.filter((c) => !c.me?.is_pinned);
        return updated.me?.is_pinned ? [updated, ...pinned, ...rest] : [...pinned, updated, ...rest];
    });
    refreshUnread(qc);
}

export function patchMessage(qc: QueryClient, chatId: string, messageId: string, patch: Partial<Message>) {
    mapMessages(qc, chatId, (m) => (m.id === messageId ? { ...m, ...patch } : m));
    patchChat(qc, chatId, (c) =>
        c.last_message?.id === messageId ? { ...c, last_message: { ...c.last_message, ...patch } } : c,
    );
}

export function removeMessage(qc: QueryClient, chatId: string, messageId: string) {
    mapMessages(qc, chatId, (m) => (m.id === messageId ? null : m));
}

/** Mark a message deleted-for-everyone locally. */
export function tombstoneMessage(qc: QueryClient, chatId: string, messageId: string) {
    patchMessage(qc, chatId, messageId, {
        is_deleted: true,
        deleted_mode: "FOR_EVERYONE",
        content: "",
        media: [],
        reactions: [],
        is_pinned: false,
    });
}

/* ------------------------------------------------------------------ */
/* Outbox: my optimistic messages (sending / failed)                   */
/* ------------------------------------------------------------------ */
// Kept under their own key so a refetch of the history never drops them.
// upsertMessage removes the entry once the real message (same
// client_msg_id) arrives from the API response or the socket.

type Outbox = Message[] | undefined;

export function outboxAdd(qc: QueryClient, message: Message) {
    qc.setQueryData<Outbox>(chatKeys.outbox(String(message.chat)), (old) => [
        message,
        ...(old ?? []).filter((m) => m.client_msg_id !== message.client_msg_id),
    ]);
}

export function outboxPatch(qc: QueryClient, chatId: string, clientMsgId: string, patch: Partial<Message>) {
    qc.setQueryData<Outbox>(chatKeys.outbox(chatId), (old) =>
        old?.map((m) => (m.client_msg_id === clientMsgId ? { ...m, ...patch } : m)),
    );
}

export function outboxRemove(qc: QueryClient, chatId: string, clientMsgId: string) {
    const old = qc.getQueryData<Outbox>(chatKeys.outbox(chatId));
    if (!old?.some((m) => m.client_msg_id === clientMsgId)) return;
    const gone = old.find((m) => m.client_msg_id === clientMsgId);
    gone?.media?.forEach((f) => f.preview_url && URL.revokeObjectURL(f.preview_url));
    qc.setQueryData<Outbox>(chatKeys.outbox(chatId), old.filter((m) => m.client_msg_id !== clientMsgId));
}

export function getOutbox(qc: QueryClient, chatId: string): Message[] {
    return qc.getQueryData<Outbox>(chatKeys.outbox(chatId)) ?? [];
}

/* ------------------------------------------------------------------ */
/* Seen                                                                */
/* ------------------------------------------------------------------ */

/**
 * Patch ONLY the seen state for messages up to `message_id` (inclusive).
 * - If the seer is me: `has_user_seen = true`, unread count 0.
 * - If the seer is someone else: their entry in `statuses` becomes "seen".
 */
export function applySeen(qc: QueryClient, event: ChatMessageSeenEventData, currentUserId: string | undefined) {
    const { chat_id: chatId, user_id: seerId, message_id: messageId, seen_at } = event;
    const isMe = !!currentUserId && seerId === currentUserId;

    const patch = (m: Message): Message => {
        if (isMe) return m.has_user_seen ? m : { ...m, has_user_seen: true };
        if (m.sender?.id === seerId || !m.statuses?.length) return m;
        let changed = false;
        const statuses = m.statuses.map((s) => {
            if (s.user?.id === seerId && s.status !== SEEN) {
                changed = true;
                return { ...s, status: SEEN, seen_at };
            }
            return s;
        });
        return changed ? { ...m, statuses } : m;
    };

    const all = getCachedMessages(qc, chatId); // newest first
    const anchor = messageId ? all.find((m) => m.id === messageId) : all[0];
    const cutoff = anchor?.created_at ?? null;

    mapMessages(qc, chatId, (m) => (cutoff === null || m.created_at <= cutoff ? patch(m) : m));

    patchChat(qc, chatId, (c) => {
        const lm = c.last_message;
        const covered = !!lm && (!messageId || lm.id === messageId || (cutoff !== null && lm.created_at <= cutoff));
        const next = covered && lm ? { ...c, last_message: patch(lm) } : c;
        if (isMe) {
            return { ...next, unread_count: 0, me: next.me ? { ...next.me, marked_unread: false } : next.me };
        }
        return next;
    });
    if (isMe) refreshUnread(qc);
}

/* ------------------------------------------------------------------ */
/* Chats                                                               */
/* ------------------------------------------------------------------ */

/** A chat was started (by me or by someone else). */
export function applyChatStart(qc: QueryClient, data: ChatStartEventData, currentUserId?: string) {
    const chat = data?.chat;
    if (chat?.id) {
        qc.setQueryData<DetailCache>(chatKeys.detail(chat.id), (old) =>
            old ? { ...old, data: { ...old.data, ...chat, me: old.data.me } } : old,
        );
    }
    if (data?.message) upsertMessage(qc, data.message, { currentUserId, skipInbox: true });
    invalidateChatLists(qc);
}

/** My personal state changed (pin/mute/archive/unread/delete). */
export function applyChatMe(qc: QueryClient, chatId: string, me: Partial<ChatMe>) {
    const before = findCachedChat(qc, chatId)?.me;
    patchChat(qc, chatId, (c) => ({
        ...c,
        me: { ...(c.me ?? ({} as ChatMe)), ...me },
    }));

    // Moving between folders / re-sorting is simplest done by the server.
    const moved =
        (me.is_archived !== undefined && me.is_archived !== before?.is_archived) ||
        (me.is_pinned !== undefined && me.is_pinned !== before?.is_pinned) ||
        (me.status !== undefined && me.status !== before?.status) ||
        !!me.cleared_at;
    if (moved) invalidateChatLists(qc);
    else refreshUnread(qc);
}

/** Remove a chat from every list (delete for me / decline). */
export function removeChatFromLists(qc: QueryClient, chatId: string) {
    for (const key of LIST_KEYS) {
        qc.setQueryData<ChatList>(key, (old) => (Array.isArray(old) ? old.filter((c) => c.id !== chatId) : old));
    }
    refreshUnread(qc);
}
