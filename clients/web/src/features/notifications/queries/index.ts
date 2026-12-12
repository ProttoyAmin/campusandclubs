import { useInfiniteQuery, useQuery } from "@tanstack/react-query";
import { useMemo } from "react";
import { notifications } from "../services/notification.service";
import type { NotificationFilters, NotificationPage } from "../types";
import { notificationKeys } from "./keys";

export { notificationKeys } from "./keys";

/** "?page=3" -> 3; null when there is no next page. */
function nextPage(page: NotificationPage, pageParam: number): number | undefined {
    return page.next ? pageParam + 1 : undefined;
}

function useFlat(pages: NotificationPage[] | undefined) {
    return useMemo(() => pages?.flatMap((p) => p.results) ?? [], [pages]);
}

/** My notifications, newest activity first, 10 a page. Kept live by the socket. */
export function useNotifications(filters: NotificationFilters = {}, enabled = true) {
    const query = useInfiniteQuery({
        queryKey: notificationKeys.list(filters),
        queryFn: ({ pageParam }) => notifications.list(filters, pageParam),
        initialPageParam: 1,
        getNextPageParam: (last, _all, pageParam) => nextPage(last, pageParam),
        enabled,
    });
    return { ...query, items: useFlat(query.data?.pages) };
}

/** Follow-request notices only. */
export function useFollowRequestNotifications(enabled = true) {
    const query = useInfiniteQuery({
        queryKey: notificationKeys.followRequests(),
        queryFn: ({ pageParam }) => notifications.followRequests(pageParam),
        initialPageParam: 1,
        getNextPageParam: (last, _all, pageParam) => nextPage(last, pageParam),
        enabled,
    });
    return { ...query, items: useFlat(query.data?.pages) };
}

/** Badge numbers. Every socket event carries fresh counts, so no polling. */
export function useNotificationCounts(enabled = true) {
    return useQuery({
        queryKey: notificationKeys.counts(),
        queryFn: () => notifications.counts(),
        enabled,
    });
}
