/**
 * Notification writes. Each is optimistic: the list and the badge change
 * at once and roll back if the request fails. The server also pushes the
 * change over the socket, which the other open tabs apply.
 *
 * MIGRATION TRACK
 *   old: none (there were no notification writes)
 *   new: useMarkNotificationRead, useMarkNotificationUnread,
 *        useMarkAllNotificationsRead, useMarkAllNotificationsSeen,
 *        useDeleteNotification
 */
import { useMutation, useQueryClient, type QueryClient } from "@tanstack/react-query";
import type { AppError } from "@/settings/app/error";
import type { MutationOverrides } from "@/shared/query/define-mutation";
import {
    findNotification,
    getCounts,
    patchNotifications,
    removeNotification,
    setCounts,
    snapshot,
    upsertNotification,
} from "../cache/notification-cache";
import { notifications } from "../services/notification.service";
import type { Notification } from "../types";

type Rollback = { rollback: () => void };

/** useMutation with a snapshot taken before `apply` and restored on error. */
function useOptimistic<TData, TVars>(
    mutationFn: (vars: TVars) => Promise<TData>,
    apply: (qc: QueryClient, vars: TVars) => void,
    settle: (qc: QueryClient, data: TData, vars: TVars) => void,
    overrides: MutationOverrides<TData, AppError, TVars> = {},
) {
    const qc = useQueryClient();
    const { onSuccess, onError, ...rest } = overrides;
    return useMutation<TData, AppError, TVars, Rollback>({
        ...rest,
        mutationFn,
        onMutate: (vars) => {
            const rollback = snapshot(qc);
            apply(qc, vars);
            return { rollback };
        },
        onError: (error, vars, context, ...more) => {
            context?.rollback();
            return onError?.(error, vars, context as never, ...more);
        },
        onSuccess: (data, vars, context, ...more) => {
            settle(qc, data, vars);
            return onSuccess?.(data, vars, context as never, ...more);
        },
    });
}

const now = () => new Date().toISOString();

export function useMarkNotificationRead(overrides?: MutationOverrides<Notification, AppError, string>) {
    return useOptimistic<Notification, string>(
        (id) => notifications.read(id),
        (qc, id) => {
            const before = findNotification(qc, id);
            patchNotifications(qc, [id], { is_read: true, is_seen: true, read_at: now() } as Partial<Notification>);
            if (before && !before.is_read) {
                const c = getCounts(qc);
                setCounts(qc, { ...c, unread: Math.max(0, c.unread - 1), unseen: before.is_seen ? c.unseen : Math.max(0, c.unseen - 1) });
            }
        },
        (qc, item) => patchNotifications(qc, [item.id], item),
        overrides,
    );
}

export function useMarkNotificationUnread(overrides?: MutationOverrides<Notification, AppError, string>) {
    return useOptimistic<Notification, string>(
        (id) => notifications.unread(id),
        (qc, id) => {
            const before = findNotification(qc, id);
            patchNotifications(qc, [id], { is_read: false, read_at: null } as Partial<Notification>);
            if (before?.is_read) {
                const c = getCounts(qc);
                setCounts(qc, { ...c, unread: c.unread + 1 });
            }
        },
        (qc, item) => upsertNotification(qc, item),
        overrides,
    );
}

export function useMarkAllNotificationsRead(overrides?: MutationOverrides<{ counts: import("../types").NotificationCounts }, AppError, void>) {
    return useOptimistic(
        () => notifications.readAll(),
        (qc) => {
            patchNotifications(qc, "all", { is_read: true, is_seen: true } as Partial<Notification>);
            setCounts(qc, { ...getCounts(qc), unread: 0, unseen: 0, follow_requests: 0 });
        },
        (qc, result) => setCounts(qc, result.counts),
        overrides,
    );
}

/** Opening the notifications page clears the badge (not the unread dots). */
export function useMarkAllNotificationsSeen(overrides?: MutationOverrides<{ counts: import("../types").NotificationCounts }, AppError, void>) {
    return useOptimistic(
        () => notifications.seenAll(),
        (qc) => {
            patchNotifications(qc, "all", { is_seen: true } as Partial<Notification>);
            setCounts(qc, { ...getCounts(qc), unseen: 0 });
        },
        (qc, result) => setCounts(qc, result.counts),
        overrides,
    );
}

export function useDeleteNotification(overrides?: MutationOverrides<null, AppError, string>) {
    return useOptimistic<null, string>(
        (id) => notifications.remove(id),
        (qc, id) => {
            const before = findNotification(qc, id);
            removeNotification(qc, id);
            if (before) {
                const c = getCounts(qc);
                setCounts(qc, {
                    ...c,
                    total: Math.max(0, c.total - 1),
                    unread: before.is_read ? c.unread : Math.max(0, c.unread - 1),
                    unseen: before.is_seen ? c.unseen : Math.max(0, c.unseen - 1),
                });
            }
        },
        () => undefined,
        overrides,
    );
}
