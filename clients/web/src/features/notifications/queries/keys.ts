import type { NotificationFilters } from "../types";

/**
 * Every notification query key. Lists live under ["notifications", "list", …]
 * so the socket handlers can patch all of them at once.
 */
export const notificationKeys = {
    all: ["notifications"] as const,
    lists: () => [...notificationKeys.all, "list"] as const,
    list: (filters: NotificationFilters = {}) => [...notificationKeys.lists(), filters] as const,
    followRequests: () => [...notificationKeys.lists(), "follow-requests"] as const,
    counts: () => [...notificationKeys.all, "counts"] as const,
};
