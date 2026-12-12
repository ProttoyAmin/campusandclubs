// realtime/handlers/notification-toast.tsx
import { toast } from "design/components/ui/toast";
import { Avatar, AvatarImage, AvatarFallback } from "design/components/ui/avatar";
import type { Notification } from "@/features/notifications/types";
import { userInitial } from "@/utils/unavailable-user";

/** A short toast for a new notice: newest actor's avatar + the message. */
export function showNotificationToast(notification: Notification) {
    const actor = notification.actors?.[0];
    toast.add({
        title: (
            <div className="flex flex-row items-center gap-3">
                <Avatar className="flex items-center justify-center">
                    <AvatarImage src={actor?.avatar ?? undefined} />
                    <AvatarFallback>{userInitial(actor)}</AvatarFallback>
                </Avatar>
                <p className="text-sm">{notification.message}</p>
            </div>
        ),
        timeout: 5000,
    });
}
