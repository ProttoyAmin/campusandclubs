// realtime/use-global-socket-events.ts
//
// Every server -> client event that must work on ANY page lives here.
// Mounted once by <RealtimeProvider> inside MainLayout.
//
// Page-specific UI state (e.g. "Alice is typing…") stays in the page's own
// hook (features/chat/hooks/use-typing-indicator.ts) and uses useSocketEvent.

import { useQueryClient } from "@tanstack/react-query";
import { useSession } from "@/features/auth/hooks";
import { ServerEvent } from "./events";
import { useSocketEvent } from "./use-socket-event";
import { applyChatStart, applySeen, upsertMessage } from "./handlers/chat-cache";
import { showNotificationToast } from "./handlers/notification-toast";

export function useGlobalSocketEvents() {
    const qc = useQueryClient();
    const { data: session } = useSession();
    const currentUserId = session?.data?.user?.id;

    // ── Chat ────────────────────────────────────────────────────────
    useSocketEvent(ServerEvent.ChatStart, (data) => {
        applyChatStart(qc, data);
    });

    useSocketEvent(ServerEvent.ChatMessage, (message) => {
        upsertMessage(qc, message);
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
