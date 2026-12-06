// realtime/socket-client.ts
//
// One websocket per browser tab. Owns connect / reconnect / send / listen.
//
// Fixes vs the old library/socket.ts:
//  - send() never drops: while the socket is CONNECTING / reconnecting, events
//    are queued and flushed on open (this was the "send skipped, not open" bug).
//  - disconnect() no longer wipes listeners, so global listeners registered
//    once (RealtimeProvider) survive logout/login or an auth flicker.
//  - No second stray `new WebSocket()` at import time.
//  - Not created during SSR, and survives Vite HMR as a single instance.

import type {
    ClientEventPayloads,
    ClientEventType,
    ServerEventPayloads,
    ServerEventType,
} from "./events";

type AnyHandler = (data: any) => void;
type ConnectionListener = (open: boolean) => void;

const MAX_QUEUE = 100;
const DEBUG = import.meta.env.DEV;

export class SocketClient {
    private ws: WebSocket | null = null;
    private listeners = new Map<string, Set<AnyHandler>>();
    private connectionListeners = new Set<ConnectionListener>();
    private queue: string[] = [];
    private reconnectAttempts = 0;
    private reconnectTimer: ReturnType<typeof setTimeout> | null = null;
    /** true while the app wants a connection (user is logged in). */
    private wanted = false;

    private readonly url: string;

    constructor(url: string) {
        this.url = url;
    }

    get isOpen() {
        return this.ws?.readyState === WebSocket.OPEN;
    }

    connect() {
        this.wanted = true;
        if (this.ws && (this.ws.readyState === WebSocket.OPEN || this.ws.readyState === WebSocket.CONNECTING)) return;
        if (this.reconnectTimer) {
            clearTimeout(this.reconnectTimer);
            this.reconnectTimer = null;
        }

        const ws = new WebSocket(this.url);
        this.ws = ws;

        ws.onopen = () => {
            if (DEBUG) console.info("[socket] open");
            this.reconnectAttempts = 0;
            this.flush();
            this.connectionListeners.forEach((l) => l(true));
        };

        ws.onmessage = (e) => {
            let parsed: { type?: string; data?: unknown;[k: string]: unknown };
            try {
                parsed = JSON.parse(e.data);
            } catch {
                console.warn("[socket] non-JSON frame ignored", e.data);
                return;
            }
            const type = parsed.type;
            if (!type) return;
            // "error" frames carry `detail` at the top level instead of `data`
            const payload = parsed.data ?? parsed;
            if (DEBUG) console.debug("[socket] ⬇ received", type, payload);
            this.listeners.get(type)?.forEach((handler) => {
                try {
                    handler(payload);
                } catch (err) {
                    console.error(`[socket] handler for "${type}" threw`, err);
                }
            });
        };

        ws.onclose = (e) => {
            if (this.ws !== ws) return; // an older socket closing, ignore
            if (DEBUG) console.info("[socket] closed", e.code, e.reason || "");
            this.ws = null;
            this.connectionListeners.forEach((l) => l(false));
            if (this.wanted && e.code !== 1000) this.scheduleReconnect();
        };

        ws.onerror = () => {
            // onclose always follows; reconnect is handled there
            if (DEBUG) console.warn("[socket] error");
        };
    }

    disconnect() {
        this.wanted = false;
        this.queue = [];
        if (this.reconnectTimer) {
            clearTimeout(this.reconnectTimer);
            this.reconnectTimer = null;
        }
        const ws = this.ws;
        this.ws = null;
        ws?.close(1000, "manual disconnect");
        this.connectionListeners.forEach((l) => l(false));
    }

    /**
     * Send an event to the server. If the socket is not open yet it is queued
     * and sent as soon as the connection opens.
     */
    send<T extends ClientEventType>(type: T, payload: ClientEventPayloads[T]) {
        const frame = JSON.stringify({ type, ...payload });
        if (this.ws?.readyState === WebSocket.OPEN) {
            if (DEBUG) console.debug("[socket] ⬆ sent", type, payload);
            this.ws.send(frame);
            return;
        }
        if (!this.wanted) {
            if (DEBUG) console.warn("[socket] not connected (logged out?), dropped:", type);
            return;
        }
        if (DEBUG) console.debug("[socket] ⏳ queued until open", type, payload);
        this.queue.push(frame);
        if (this.queue.length > MAX_QUEUE) this.queue.shift();
        this.connect();
    }

    /** Subscribe to a server event. Returns an unsubscribe function. */
    on<T extends ServerEventType>(type: T, handler: (data: ServerEventPayloads[T]) => void) {
        let set = this.listeners.get(type);
        if (!set) {
            set = new Set();
            this.listeners.set(type, set);
        }
        set.add(handler as AnyHandler);
        return () => {
            set!.delete(handler as AnyHandler);
        };
    }

    /** Called with true on (re)connect and false on close. */
    onConnectionChange(listener: ConnectionListener) {
        this.connectionListeners.add(listener);
        return () => {
            this.connectionListeners.delete(listener);
        };
    }

    private flush() {
        if (!this.ws || this.ws.readyState !== WebSocket.OPEN) return;
        const pending = this.queue;
        this.queue = [];
        for (const frame of pending) {
            if (DEBUG) console.debug("[socket] ⬆ sent (from queue)", JSON.parse(frame).type);
            this.ws.send(frame);
        }
    }

    private scheduleReconnect() {
        const delay = Math.min(1000 * 2 ** this.reconnectAttempts, 30000);
        this.reconnectAttempts++;
        this.reconnectTimer = setTimeout(() => {
            this.reconnectTimer = null;
            if (this.wanted) this.connect();
        }, delay);
    }
}

const SOCKET_URL = "ws://localhost:8000/ws/socket/";

// Keep exactly one instance per tab, even across Vite hot reloads.
const globalKey = "__campus_socket__";
const g = globalThis as unknown as Record<string, SocketClient | undefined>;

export const socket: SocketClient = g[globalKey] ?? (g[globalKey] = new SocketClient(SOCKET_URL));
