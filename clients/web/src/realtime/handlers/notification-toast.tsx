// realtime/handlers/notification-toast.tsx
import { toast } from "design/components/ui/toast";
import { Avatar, AvatarImage, AvatarFallback } from "design/components/ui/avatar";
import type { NotificationCreatedEventData } from "../events";

export function showNotificationToast(data: NotificationCreatedEventData) {
    const username = data?.actor?.username ?? "";
    toast.add({
        title: (
            <div className="flex flex-row gap-4">
                <Avatar className="flex items-center justify-center">
                    <AvatarImage src={data?.actor?.avatar ?? undefined} />
                    <AvatarFallback>{username[0]}</AvatarFallback>
                </Avatar>
                <div className="flex flex-col">
                    <p className="text-sm font-semibold">{username}</p>
                    <p className="text-xs text-muted-foreground">{data?.content}</p>
                </div>
            </div>
        ),
        timeout: 5000,
    });
}
