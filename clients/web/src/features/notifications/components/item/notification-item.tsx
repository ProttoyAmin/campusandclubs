import { useNavigate } from "react-router-dom";
import { getTimeAgo } from "@/utils/format-date";
import { cn } from "design/lib/utils";
import { targetLink } from "../../lib/target-link";
import { useMarkNotificationRead } from "../../mutations";
import type { Notification } from "../../types";
import { verbView } from "../verbs";
import ActorAvatars from "./actor-avatars";
import NotificationActions from "./notification-actions";
import UnreadDot from "./unread-dot";

/**
 * One notice: avatars, the server's sentence, time, the verb's extra
 * (request buttons, post preview), an unread dot and a "…" menu.
 * Clicking marks it read and opens its target.
 */
export function NotificationItem({ notification }: { notification: Notification }) {
    const navigate = useNavigate();
    const markRead = useMarkNotificationRead();
    const { Extra } = verbView(notification.verb);
    const href = targetLink(notification);

    const open = () => {
        if (!notification.is_read) markRead.mutate(notification.id);
        if (href) navigate(href);
    };

    return (
        <div
            role={href ? "link" : undefined}
            tabIndex={0}
            onClick={open}
            onKeyDown={(e) => e.key === "Enter" && open()}
            className={cn(
                "flex w-full items-start gap-3 px-4 py-3 transition-colors hover:bg-muted",
                href && "cursor-pointer",
                !notification.is_read && "bg-primary/5",
            )}
        >
            <ActorAvatars notification={notification} />
            <div className="flex min-w-0 flex-1 flex-col gap-1.5">
                <p className={cn("text-sm", !notification.is_read && "font-medium")}>{notification.message}</p>
                <small className="text-xs text-muted-foreground">{getTimeAgo(notification.updated_at)}</small>
                {Extra && (
                    // Buttons inside the extra must not open the target.
                    <div onClick={(e) => e.stopPropagation()}>
                        <Extra notification={notification} />
                    </div>
                )}
            </div>
            <UnreadDot unread={!notification.is_read} />
            <NotificationActions notification={notification} />
        </div>
    );
}

export default NotificationItem;
