// realtime/handlers/incoming-message.ts
//
// ONE place that reacts to "a message arrived" in the UI, whether it came as
// chat:message (existing chat) or chat:start (first message of a new chat).
// Cache updates live in chat-cache.ts; this file is only about alerting the user.
//
// Add new side effects here so every entry point gets them for free:
//   - toast            (done)
//   - sound            (later: playMessageSound(), skipped when muted like the toast)
//   - sidebar badge    (done: chat-cache refreshes ["chats", "unread"]; see ChatsNavIcon)
import type { QueryClient } from "@tanstack/react-query";
import type { Message } from "@/features/chat/http/chat.http";
import { findCachedChat } from "./chat-cache";
import { showMessageToast } from "./message-toast";

export type IncomingMessageContext = {
    currentUserId: string | undefined;
    pathname: string;
};

/** true on /chats, /chats/new, /chats/:id, ... (but not e.g. /chatsfoo) */
export const isChatRoute = (pathname: string) =>
    pathname === "/chats" || pathname.startsWith("/chats/");

export function isChatMuted(qc: QueryClient, chatId: string): boolean {
    const me = findCachedChat(qc, chatId)?.me;
    if (!me?.is_muted) return false;
    return !me.muted_until || new Date(me.muted_until).getTime() > Date.now();
}

export function onIncomingMessage(qc: QueryClient, message: Message | undefined, ctx: IncomingMessageContext) {
    if (!message) return;
    const fromMe = !!ctx.currentUserId && message.sender?.id === ctx.currentUserId;
    if (fromMe) return;
    if (isChatMuted(qc, String(message.chat))) return;

    // Inside /chats the inbox and the open conversation already show it.
    if (!isChatRoute(ctx.pathname)) {
        showMessageToast(message);
    }
}
