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
    applyChatMe,
    applyChatStart,
    applySeen,
    chatKeys,
    patchChat,
    patchMessage,
    removeChatFromLists,
    removeMessage,
    tombstoneMessage,
    upsertMessage,
} from "./handlers/chat-cache";
import { showNotificationToast } from "./handlers/notification-toast";
import {
    applyNotificationDeleted,
    applyNotificationItem,
    applyNotificationRead,
    applyNotificationSeen,
} from "./handlers/notification-cache";
import { routes } from "@/settings/routes";
import { onIncomingMessage } from "./handlers/incoming-message";

export function useGlobalSocketEvents() {
    const qc = useQueryClient();
    const { data: session } = useSession();
    const currentUserId = session?.data?.user?.id;
    // useSocketEvent keeps the latest handler in a ref, so the handlers below
    // always see the current pathname / user without re-subscribing.
    const { pathname } = useLocation();

    // ── Chat: new messages ──────────────────────────────────────────
    useSocketEvent(ServerEvent.ChatStart, (data) => {
        applyChatStart(qc, data, currentUserId);
        onIncomingMessage(qc, data?.message ?? undefined, { currentUserId, pathname });
    });

    useSocketEvent(ServerEvent.ChatMessage, (message) => {
        upsertMessage(qc, message, { currentUserId });
        onIncomingMessage(qc, message, { currentUserId, pathname });
    });

    // ── Chat: changes to existing messages ──────────────────────────
    useSocketEvent(ServerEvent.ChatMessageUpdate, (message) => {
        upsertMessage(qc, message, { currentUserId, keepReceipts: true, skipInbox: true });
    });

    useSocketEvent(ServerEvent.ChatMessageEdit, (message) => {
        upsertMessage(qc, message, { currentUserId, keepReceipts: true, skipInbox: true });
    });

    useSocketEvent(ServerEvent.ChatMessageDelete, (data) => {
        tombstoneMessage(qc, data.chat_id, data.message_id);
    });

    useSocketEvent(ServerEvent.ChatMessageHide, (data) => {
        removeMessage(qc, data.chat_id, data.message_id);
    });

    useSocketEvent(ServerEvent.ChatMessagePin, (data) => {
        patchMessage(qc, data.chat_id, data.message_id, {
            is_pinned: data.is_pinned,
            pinned_at: data.pinned_at,
        });
    });

    useSocketEvent(ServerEvent.ChatReaction, (data) => {
        patchMessage(qc, data.chat_id, data.message_id, { reactions: data.reactions });
    });

    useSocketEvent(ServerEvent.ChatMessageSeen, (data) => {
        applySeen(qc, data, currentUserId);
    });

    // ── Chat: my own state changed in another tab ───────────────────
    useSocketEvent(ServerEvent.ChatUpdate, (data) => {
        applyChatMe(qc, data.chat_id, data.me);
    });

    useSocketEvent(ServerEvent.ChatRename, (data) => {
        // ChatResponse.name is typed string; the API sends null for "no name".
        patchChat(qc, data.chat_id, (c) => ({ ...c, name: data.name as string }));
    });

    useSocketEvent(ServerEvent.ChatDelete, (data) => {
        removeChatFromLists(qc, data.chat_id);
        qc.removeQueries({ queryKey: chatKeys.detail(data.chat_id) });
        qc.removeQueries({ queryKey: chatKeys.messages(data.chat_id) });
    });

    // ── Notifications ───────────────────────────────────────────────
    // Every event carries the item (same shape as the list) and fresh counts.
    useSocketEvent(ServerEvent.NotificationCreated, (data) => {
        applyNotificationItem(qc, data);
        // The list already shows it on the notifications pages.
        if (data?.notification && !pathname.startsWith(routes.notification.base)) {
            showNotificationToast(data.notification);
        }
    });
    useSocketEvent(ServerEvent.NotificationUpdated, (data) => applyNotificationItem(qc, data));
    useSocketEvent(ServerEvent.NotificationRead, (data) => applyNotificationRead(qc, data));
    useSocketEvent(ServerEvent.NotificationSeen, (data) => applyNotificationSeen(qc, data));
    useSocketEvent(ServerEvent.NotificationDeleted, (data) => applyNotificationDeleted(qc, data));

    // ── Errors from the consumer ────────────────────────────────────
    useSocketEvent(ServerEvent.Error, (data) => {
        console.warn("[socket] server error:", data?.detail ?? data);
    });
}
