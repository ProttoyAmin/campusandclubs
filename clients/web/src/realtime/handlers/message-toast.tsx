// realtime/handlers/message-toast.tsx
//
// Plain function, NOT a hook: it can be called from a socket callback.
// Deciding WHETHER to show it (who sent it, which page we're on) happens in
// use-global-socket-events.ts, where hooks like useSession/useLocation are allowed.
import { toast } from "design/components/ui/toast";
import { Avatar, AvatarImage, AvatarFallback } from "design/components/ui/avatar";
import type { ChatMessageEventData } from "../events";
import { Link } from "react-router-dom";
import { paths } from "@/settings/routes";

export function showMessageToast(data: ChatMessageEventData) {
    const username = data?.sender?.username ?? "";

    toast.add({
        title: (
            <Link to={paths.private.chat.inbox(data?.chat)}>
                <div className="flex flex-row gap-4">
                    <Avatar className="flex items-center justify-center">
                        <AvatarImage src={data?.sender?.avatar ?? undefined} />
                        <AvatarFallback>{username[0]}</AvatarFallback>
                    </Avatar>
                    <div className="flex flex-col">
                        <p className="text-sm font-semibold">{username}</p>
                        <p className="text-xs text-muted-foreground">{data?.content ?? ""}</p>
                    </div>
                </div></Link>
        ),
        timeout: 5000,
    });
}
