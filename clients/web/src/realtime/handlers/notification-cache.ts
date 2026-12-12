// realtime/handlers/notification-cache.ts
//
// Server -> cache for notification events. The server sends the item in the
// same shape as the REST list plus fresh counts, so nothing is refetched.
import type { QueryClient } from "@tanstack/react-query";
import {
    patchNotifications,
    removeNotification,
    setCounts,
    upsertNotification,
} from "@/features/notifications/cache/notification-cache";
import type {
    NotificationDeletedEventData,
    NotificationItemEventData,
    NotificationReadEventData,
    NotificationSeenEventData,
} from "../events";

export function applyNotificationItem(qc: QueryClient, data: NotificationItemEventData) {
    if (data?.notification) upsertNotification(qc, data.notification);
    setCounts(qc, data?.counts);
}

export function applyNotificationRead(qc: QueryClient, data: NotificationReadEventData) {
    const now = new Date().toISOString();
    patchNotifications(qc, data.all ? "all" : data.ids ?? [], { is_read: true, is_seen: true, read_at: now, seen_at: now });
    setCounts(qc, data.counts);
}

export function applyNotificationSeen(qc: QueryClient, data: NotificationSeenEventData) {
    patchNotifications(qc, "all", { is_seen: true });
    setCounts(qc, data.counts);
}

export function applyNotificationDeleted(qc: QueryClient, data: NotificationDeletedEventData) {
    removeNotification(qc, data.id);
    setCounts(qc, data.counts);
}
