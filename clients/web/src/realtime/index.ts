// realtime/ — everything websocket related.
//
//   events.ts                    event names + payload types (SENT vs RECEIVED)
//   socket-client.ts             the single connection (queue, reconnect, send, on)
//   use-socket-event.ts          hook to listen to a server event in a component
//   use-global-socket-events.ts  listeners that must run on every page
//   realtime-provider.tsx        connects on login, mounts the global listeners
//   handlers/                    what each received event does (cache patches, toasts)

export { ClientEvent, ServerEvent } from "./events";
export type * from "./events";
export { socket } from "./socket-client";
export { useSocketEvent } from "./use-socket-event";
export { RealtimeProvider } from "./realtime-provider";
