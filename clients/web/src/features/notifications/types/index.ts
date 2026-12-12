/**
 * Notification types. The shapes come from the generated SDK (backend
 * NotificationSerializer); this file only narrows what the SDK leaves loose.
 */
import type {
    Notification as ApiNotification,
    NotificationCounts,
    NotificationPage as ApiNotificationPage,
    NotificationTarget as ApiNotificationTarget,
    UserMinimal,
    VerbEnum,
} from "@campus/api";

export type NotificationVerb = VerbEnum;
export type NotificationActor = UserMinimal;
export type { NotificationCounts };

export type NotificationClubRef = { id: number | string; slug: string; name: string };

export type NotificationTarget = Omit<ApiNotificationTarget, "club"> & {
    club?: NotificationClubRef | null;
};

export type Notification = Omit<ApiNotification, "target"> & {
    target: NotificationTarget | null;
};

export type NotificationPage = Omit<ApiNotificationPage, "results"> & {
    results: Notification[];
};

export type NotificationFilters = {
    verb?: NotificationVerb;
    unread?: boolean;
};

export const EMPTY_COUNTS: NotificationCounts = { total: 0, unread: 0, unseen: 0, follow_requests: 0 };
