import { useMemo } from "react";
import { useSession } from "@/features/auth/hooks";
import type { ChatViewer } from "../http/chat.http";

/** The signed-in user shaped like a message sender. */
export function useChatMe(): ChatViewer | undefined {
    const { data: session } = useSession();
    const user = session?.data?.user as { id: string; username: string; avatar?: string | null } | undefined;
    return useMemo(
        () => (user?.id ? { id: user.id, username: user.username, avatar: user.avatar ?? null } : undefined),
        [user?.id, user?.username, user?.avatar],
    );
}
