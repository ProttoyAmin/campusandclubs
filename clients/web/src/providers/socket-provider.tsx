// providers/socket-provider.tsx
import { useEffect } from "react";
import { useSession } from "@/features/auth/hooks";
import { socket } from "@/library/socket";

export function SocketProvider({ children }: { children: React.ReactNode }) {
    const { data: session } = useSession();
    const isAuthenticated = session?.data?.authenticated;

    useEffect(() => {
        if (isAuthenticated) {
            socket.connect();
        } else {
            socket.disconnect();
        }
    }, [isAuthenticated]);

    return <>{children}</>;
}