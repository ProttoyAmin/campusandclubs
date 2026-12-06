// realtime/handlers/chat-cache.ts
//
// Pure React Query cache updates for chat events. No API calls unless the
// cache we need to patch is not there (then we just mark it stale).
//
// Cache keys used by features/chat/hooks/chat.hooks.ts:
//   ["chats"]                     -> AxiosResponse<ChatResponse[]>
//   ["chats", "pending"]          -> pending requests
//   ["chats", chatId]             -> AxiosResponse<ChatResponse>
//   ["chats", chatId, "messages"] -> AxiosResponse<MessageListResponse> (newest first)

import type { AxiosResponse } from "axios";
import type { QueryClient } from "@tanstack/react-query";
import type { ChatResponse, Message, MessageListResponse } from "@/features/chat/http/chat.http";
import type { ChatMessageSeenEventData, ChatStartEventData } from "../events";

export const chatKeys = {
    list: ["chats"] as const,
    pending: ["chats", "pending"] as const,
    detail: (chatId: string) => ["chats", chatId] as const,
    messages: (chatId: string) => ["chats", chatId, "messages"] as const,
};

type ChatListCache = AxiosResponse<ChatResponse[]> | undefined;
type MessagesCache = AxiosResponse<MessageListResponse> | undefined;

const SEEN = "seen";

/** Add (or replace, if the id already exists) a message in the chat's message cache. */
export function upsertMessage(qc: QueryClient, message: Message) {
    const chatId = String(message.chat);
    const key = chatKeys.messages(chatId);

    if (qc.getQueryData(key)) {
        qc.setQueryData<MessagesCache>(key, (old) => {
            if (!old?.data?.data) return old;
            const list = old.data.data;
            const idx = list.findIndex((m) => m.id === message.id);
            const next = idx === -1
                ? [message, ...list]                          // newest first
                : list.map((m, i) => (i === idx ? { ...m, ...message, has_user_seen: m.has_user_seen || message.has_user_seen } : m));
            return { ...old, data: { ...old.data, data: next } };
        });
    }

    bumpChatInList(qc, chatId, message);
}

/** Put the new last_message on the chat and move the chat to the top of the inbox. */
function bumpChatInList(qc: QueryClient, chatId: string, message: Message) {
    const list = qc.getQueryData<ChatListCache>(chatKeys.list);
    if (!list?.data) return; // inbox not loaded yet, it will fetch fresh when opened

    const existing = list.data.find((c) => c.id === chatId);
    if (!existing) {
        // a chat we don't have locally yet: this is the one case we refetch
        qc.invalidateQueries({ queryKey: chatKeys.list, exact: true });
        return;
    }

    // keep "seen" if we already marked this message seen locally
    const prev = existing.last_message;
    const last_message = prev?.id === message.id
        ? { ...message, has_user_seen: prev.has_user_seen || message.has_user_seen }
        : message;

    qc.setQueryData<ChatListCache>(chatKeys.list, (old) => {
        if (!old?.data) return old;
        const others = old.data.filter((c) => c.id !== chatId);
        return { ...old, data: [{ ...existing, last_message }, ...others] };
    });
}

/**
 * Patch ONLY the seen state for messages up to `message_id` (inclusive).
 * - If the seer is me: `has_user_seen = true`.
 * - If the seer is someone else: their entry in `statuses` becomes "seen".
 * Nothing else in the cache is touched and no request is made.
 */
export function applySeen(qc: QueryClient, event: ChatMessageSeenEventData, currentUserId: string | undefined) {
    const { chat_id: chatId, user_id: seerId, message_id: messageId } = event;
    const isMe = !!currentUserId && seerId === currentUserId;

    const patchMessage = (m: Message): Message => {
        if (isMe) return m.has_user_seen ? m : { ...m, has_user_seen: true };
        if (!m.statuses?.length) return m;
        let changed = false;
        const statuses = m.statuses.map((s) => {
            if (s.user?.id === seerId && s.status !== SEEN) {
                changed = true;
                return { ...s, status: SEEN };
            }
            return s;
        });
        return changed ? { ...m, statuses } : m;
    };

    let seenCutoff: string | null = null; // created_at of the seen message, if we know it

    qc.setQueryData<MessagesCache>(chatKeys.messages(chatId), (old) => {
        if (!old?.data?.data) return old;
        const list = old.data.data; // newest first
        const idx = messageId ? list.findIndex((m) => m.id === messageId) : 0;
        const from = idx === -1 ? 0 : idx; // unknown id -> treat everything we have as seen
        if (idx > -1 && list[idx]) seenCutoff = list[idx].created_at;
        const next = list.map((m, i) => (i >= from ? patchMessage(m) : m));
        return { ...old, data: { ...old.data, data: next } };
    });

    qc.setQueryData<ChatListCache>(chatKeys.list, (old) => {
        if (!old?.data) return old;
        return {
            ...old,
            data: old.data.map((c) => {
                if (c.id !== chatId || !c.last_message) return c;
                const lm = c.last_message;
                const covered = !messageId || lm.id === messageId || (seenCutoff !== null && lm.created_at <= seenCutoff);
                return covered ? { ...c, last_message: patchMessage(lm) } : c;
            }),
        };
    });
}

/** A chat was started (by me or by someone else). */
export function applyChatStart(qc: QueryClient, data: ChatStartEventData) {
    const chat = data?.chat;
    if (chat?.id) {
        qc.setQueryData(chatKeys.detail(chat.id), (old: AxiosResponse<ChatResponse> | undefined) =>
            old ? { ...old, data: { ...old.data, ...chat } } : old,
        );
    }
    if (data?.message) upsertMessage(qc, data.message);

    // new chats / requests change membership & pending state: refetch those two lists only
    qc.invalidateQueries({ queryKey: chatKeys.list, exact: true });
    qc.invalidateQueries({ queryKey: chatKeys.pending, exact: true });
}
