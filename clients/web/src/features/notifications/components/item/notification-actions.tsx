import { HugeiconsIcon } from "@hugeicons/react";
import { Delete02Icon, Mail01Icon, MailOpen01Icon, MoreHorizontalIcon } from "@hugeicons/core-free-icons";
import {
    DropdownMenu,
    DropdownMenuContent,
    DropdownMenuGroup,
    DropdownMenuItem,
    DropdownMenuTrigger,
} from "design/components/ui/dropdown-menu";
import { useDeleteNotification, useMarkNotificationRead, useMarkNotificationUnread } from "../../mutations";
import type { Notification } from "../../types";

/** "…" menu on a notice: mark read/unread, delete. */
export function NotificationActions({ notification }: { notification: Notification }) {
    const read = useMarkNotificationRead();
    const unread = useMarkNotificationUnread();
    const remove = useDeleteNotification();

    return (
        <DropdownMenu>
            <DropdownMenuTrigger
                render={
                    <button
                        aria-label="Notification options"
                        onClick={(e) => e.stopPropagation()}
                        className="rounded-full p-1.5 text-muted-foreground hover:bg-muted-foreground/10"
                    >
                        <HugeiconsIcon icon={MoreHorizontalIcon} size={18} />
                    </button>
                }
            />
            <DropdownMenuContent align="end" className={"w-40"}>
                <DropdownMenuGroup>
                    {notification.is_read ? (
                        <DropdownMenuItem onClick={() => unread.mutate(notification.id)}>
                            <HugeiconsIcon icon={Mail01Icon} size={16} /> Mark as unread
                        </DropdownMenuItem>
                    ) : (
                        <DropdownMenuItem onClick={() => read.mutate(notification.id)}>
                            <HugeiconsIcon icon={MailOpen01Icon} size={16} /> Mark as read
                        </DropdownMenuItem>
                    )}
                    <DropdownMenuItem variant="destructive" onClick={() => remove.mutate(notification.id)}>
                        <HugeiconsIcon icon={Delete02Icon} size={16} /> Delete
                    </DropdownMenuItem>
                </DropdownMenuGroup>
            </DropdownMenuContent>
        </DropdownMenu>
    );
}

export default NotificationActions;
