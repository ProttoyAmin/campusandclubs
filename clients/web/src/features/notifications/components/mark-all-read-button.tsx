import { HugeiconsIcon } from "@hugeicons/react";
import { Tick02Icon } from "@hugeicons/core-free-icons";
import { useMarkAllNotificationsRead } from "../mutations";
import { useNotificationCounts } from "../queries";

export function MarkAllReadButton() {
    const { data: counts } = useNotificationCounts();
    const readAll = useMarkAllNotificationsRead();
    if (!counts?.unread) return null;
    return (
        <button
            onClick={() => readAll.mutate()}
            disabled={readAll.isPending}
            className="flex items-center gap-1.5 rounded-full px-3 py-1.5 text-sm text-muted-foreground hover:bg-muted-foreground/10"
        >
            <HugeiconsIcon icon={Tick02Icon} size={16} /> Mark all read
        </button>
    );
}

export default MarkAllReadButton;
