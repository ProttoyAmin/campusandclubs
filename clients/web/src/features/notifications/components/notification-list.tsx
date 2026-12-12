import { Empty, EmptyDescription, EmptyHeader, EmptyTitle } from "design/components/ui/empty";
import type { useNotifications } from "../queries";
import NotificationItem from "./item/notification-item";
import NotificationSkeleton from "./item/notification-skeleton";
import LoadMore from "./load-more";

type ListQuery = ReturnType<typeof useNotifications>;

/** Renders any notification list query: skeletons, error, empty, items, infinite scroll. */
export function NotificationList({ query, emptyText = "You're all caught up." }: { query: ListQuery; emptyText?: string }) {
    if (query.isPending) {
        return <>{Array.from({ length: 6 }).map((_, i) => <NotificationSkeleton key={i} />)}</>;
    }
    if (query.isError) {
        return <p className="p-6 text-center text-sm text-muted-foreground">Couldn't load notifications.</p>;
    }
    if (query.items.length === 0) {
        return (
            <Empty>
                <EmptyHeader>
                    <EmptyTitle>No notifications</EmptyTitle>
                    <EmptyDescription>{emptyText}</EmptyDescription>
                </EmptyHeader>
            </Empty>
        );
    }
    return (
        <div className="flex flex-col divide-y">
            {query.items.map((n) => <NotificationItem key={n.id} notification={n} />)}
            <LoadMore onVisible={() => query.fetchNextPage()} loading={query.isFetchingNextPage} hasMore={!!query.hasNextPage} />
        </div>
    );
}

export default NotificationList;
