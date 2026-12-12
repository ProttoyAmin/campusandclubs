import { useEffect } from "react";
import { ClientEvent, socket } from "@/realtime";
import { useNotificationCounts } from "../queries";
import { useMarkAllNotificationsSeen } from "../mutations";

/**
 * Opening the notifications page clears the bell badge. Sent once per
 * visit, and only when something is unseen. Uses REST so the counts come
 * back right away; the server then tells the other tabs over the socket.
 */
export function useMarkSeenOnOpen() {
    const { data: counts } = useNotificationCounts();
    const seen = useMarkAllNotificationsSeen();
    const unseen = counts?.unseen ?? 0;
    useEffect(() => {
        if (unseen > 0 && !seen.isPending) seen.mutate();
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [unseen > 0]);
}

/** Socket alternative (no response needed), e.g. for a dropdown panel. */
export const sendSeen = () => socket.send(ClientEvent.NotificationSeen, {});
