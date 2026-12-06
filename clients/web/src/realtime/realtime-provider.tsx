// realtime/realtime-provider.tsx
//
// Mount once (MainLayout). It:
//  1. opens the socket when the user is logged in and closes it on logout
//  2. registers every global listener (chat cache, notifications, ...)

import { useEffect, type ReactNode } from "react";
import { useSession } from "@/features/auth/hooks";
import { socket } from "./socket-client";
import { useGlobalSocketEvents } from "./use-global-socket-events";

export function RealtimeProvider({ children }: { children: ReactNode }) {
    const { data, isPending } = useSession();
    const isAuthenticated = data?.data.authenticated;

    useEffect(() => {
        if (isPending) return; // don't tear the socket down while the session is still loading
        if (isAuthenticated) socket.connect();
        else socket.disconnect();
    }, [isAuthenticated, isPending]);

    useGlobalSocketEvents();

    return <>{children}</>;
}
