// realtime/use-socket-event.ts
import { useEffect, useRef } from "react";
import { socket } from "./socket-client";
import type { ServerEventPayloads, ServerEventType } from "./events";

/**
 * Listen to a server -> client event while the calling component is mounted.
 * The handler can be an inline function: it is kept in a ref, so the
 * subscription is created once per event type instead of on every render.
 */
export function useSocketEvent<T extends ServerEventType>(
    type: T,
    handler: (data: ServerEventPayloads[T]) => void,
) {
    const handlerRef = useRef(handler);
    useEffect(() => {
        handlerRef.current = handler;
    });

    useEffect(() => {
        return socket.on(type, (data) => handlerRef.current(data));
    }, [type]);
}
