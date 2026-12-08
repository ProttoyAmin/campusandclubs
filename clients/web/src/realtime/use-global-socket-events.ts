// realtime/use-global-socket-events.ts
//
// Every server -> client event that must work on ANY page lives here.
// Mounted once by <RealtimeProvider> inside MainLayout.
//
// Page-specific UI state (e.g. "Alice is typing…") stays in the page's own
// hook (features/chat/hooks/use-typing-indicator.ts) and uses useSocketEvent.

import { useQueryClient } from "@tanstack/react-query";
import { useLocation } from "react-router-dom";
import { useSession } from "@/features/auth/hooks";
import { ServerEvent } from "./events";
import { useSocketEvent } from "./use-socket-event";
import {
    applyChatStart,
    applySeen,
    upsertMessage,
} from "./handlers/chat-cache";
import { showNotificationToast } from "./handlers/notification-toast";
import { showMessageToast } from "./handlers/message-toast";
import { routes } from "@/settings/routes";

/** true on /chats, /chats/new, /chats/:id, ... (but not e.g. /chatsfoo) */
const isChatRoute = (pathname: string) =>
    pathname === routes.chat.chats || pathname.startsWith(routes.chat.chats);

export function useGlobalSocketEvents() {
    const qc = useQueryClient();
    const { data: session } = useSession();
    const currentUserId = session?.data?.user?.id;
    // useSocketEvent keeps the latest handler in a ref, so the handlers below
    // always see the current pathname / user without re-subscribing.
    const { pathname } = useLocation();

    // ── Chat ────────────────────────────────────────────────────────
    useSocketEvent(ServerEvent.ChatStart, (data) => {
        applyChatStart(qc, data);
    });

    useSocketEvent(ServerEvent.ChatMessage, (message) => {
        upsertMessage(qc, message);

        // Toast only for messages from someone else, and only outside the chat pages
        // (inside /chats the inbox and the open conversation already show it).
        const fromMe = !!currentUserId && message?.sender?.id === currentUserId;
        if (!fromMe && !isChatRoute(pathname)) showMessageToast(message);
    });

    useSocketEvent(ServerEvent.ChatMessageSeen, (data) => {
        applySeen(qc, data, currentUserId);
    });

    // ── Notifications ───────────────────────────────────────────────
    useSocketEvent(ServerEvent.NotificationCreated, (data) => {
        qc.invalidateQueries({ queryKey: ["notifications"] });
        showNotificationToast(data);
    });

    // ── Errors from the consumer ────────────────────────────────────
    useSocketEvent(ServerEvent.Error, (data) => {
        console.warn("[socket] server error:", data?.detail ?? data);
    });
}
