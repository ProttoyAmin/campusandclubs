/**
 * Cache patches shared by the mutations (optimistic updates) and the socket
 * handlers (changes from other tabs / the server). One place decides how a
 * change lands in every cached list and in the counts.
 */
import type { InfiniteData, QueryClient, QueryKey } from "@tanstack/react-query";
import { notificationKeys } from "../queries/keys";
import {
    EMPTY_COUNTS,
    type Notification,
    type NotificationCounts,
    type NotificationFilters,
    type NotificationPage,
} from "../types";

type Pages = InfiniteData<NotificationPage, number>;

const FOLLOW_REQUEST = "follow_request";

/** Does an item belong in the list cached under `key`? */
function belongsIn(key: QueryKey, item: Notification): boolean {
    const scope = key[2];
    if (scope === "follow-requests") return item.verb === FOLLOW_REQUEST;
    const filters = (scope ?? {}) as NotificationFilters;
    if (filters.verb && filters.verb !== item.verb) return false;
    if (filters.unread === true && item.is_read) return false;
    if (filters.unread === false && !item.is_read) return false;
    return true;
}

function eachList(qc: QueryClient, fn: (key: QueryKey, data: Pages) => Pages | undefined) {
    for (const [key, data] of qc.getQueriesData<Pages>({ queryKey: notificationKeys.lists() })) {
        if (!data?.pages) continue;
        const next = fn(key, data);
        if (next) qc.setQueryData<Pages>(key, next);
    }
}

function mapItems(data: Pages, fn: (n: Notification) => Notification | null): Pages {
    return {
        ...data,
        pages: data.pages.map((page) => {
            const results = page.results.map(fn).filter((n): n is Notification => n !== null);
            const removed = page.results.length - results.length;
            return { ...page, results, count: Math.max(0, page.count - removed) };
        }),
    };
}

/* ----------------------------------- counts ---------------------------------- */

export function setCounts(qc: QueryClient, counts: NotificationCounts | undefined) {
    if (counts) qc.setQueryData(notificationKeys.counts(), { ...EMPTY_COUNTS, ...counts });
}

export function getCounts(qc: QueryClient): NotificationCounts {
    return qc.getQueryData<NotificationCounts>(notificationKeys.counts()) ?? EMPTY_COUNTS;
}

/* ----------------------------------- items ----------------------------------- */

/** New or changed notice: drop old copies, put it on top of every list it fits. */
export function upsertNotification(qc: QueryClient, item: Notification) {
    eachList(qc, (key, data) => {
        const without = mapItems(data, (n) => (n.id === item.id ? null : n));
        if (!belongsIn(key, item) || without.pages.length === 0) return without;
        const [first, ...rest] = without.pages;
        return { ...without, pages: [{ ...first, results: [item, ...first.results], count: first.count + 1 }, ...rest] };
    });
}

/** Patch fields of notices by id (`ids = "all"` patches every notice). */
export function patchNotifications(qc: QueryClient, ids: string[] | "all", patch: Partial<Notification>) {
    const match = ids === "all" ? () => true : (n: Notification) => ids.includes(n.id);
    eachList(qc, (key, data) =>
        mapItems(data, (n) => {
            if (!match(n)) return n;
            const next = { ...n, ...patch };
            return belongsIn(key, next) ? next : null;
        }),
    );
}

export function removeNotification(qc: QueryClient, id: string) {
    eachList(qc, (_key, data) => mapItems(data, (n) => (n.id === id ? null : n)));
}

/** Find a cached notice (any list) — used to roll back optimistic changes. */
export function findNotification(qc: QueryClient, id: string): Notification | undefined {
    for (const [, data] of qc.getQueriesData<Pages>({ queryKey: notificationKeys.lists() })) {
        for (const page of data?.pages ?? []) {
            const hit = page.results.find((n) => n.id === id);
            if (hit) return hit;
        }
    }
    return undefined;
}

/** Snapshot every list + counts, for onError rollback. */
export function snapshot(qc: QueryClient) {
    const lists = qc.getQueriesData<Pages>({ queryKey: notificationKeys.lists() });
    const counts = qc.getQueryData<NotificationCounts>(notificationKeys.counts());
    return () => {
        for (const [key, data] of lists) qc.setQueryData(key, data);
        qc.setQueryData(notificationKeys.counts(), counts);
    };
}
