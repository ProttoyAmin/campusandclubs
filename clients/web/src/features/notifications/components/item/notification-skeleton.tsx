import { Skeleton } from "design/components/ui/skeleton";

export function NotificationSkeleton() {
    return (
        <div className="flex gap-3 px-4 py-3">
            <Skeleton className="size-12 rounded-full" />
            <div className="flex w-1/2 flex-col gap-2">
                <Skeleton className="h-4 w-3/4" />
                <Skeleton className="h-3 w-1/3" />
            </div>
        </div>
    );
}

export default NotificationSkeleton;
