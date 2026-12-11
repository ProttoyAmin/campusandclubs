import type { Message } from "./http/chat.http";
import { reactionsOf } from "@/shared/components/conversation/utils";

// Formatting, timeline and quick reactions are shared with every conversation UI.
export {
    QUICK_REACTIONS,
    TIMELINE_GAP_MS,
    formatDay,
    formatFull,
    formatSeparator,
    formatTime,
    startsNewBlock,
    timeAgo,
} from "@/shared/components/conversation/utils";

/* Mirrors apps/realtime/policies/chat.py (MessagePolicy). The server decides; these only hide buttons. */
export const EDIT_WINDOW_MS = 15 * 60 * 1000;
export const DELETE_FOR_EVERYONE_WINDOW_MS = 24 * 60 * 60 * 1000;

const age = (iso: string) => Date.now() - new Date(iso).getTime();

export const isLocalMessage = (m: Message) => !!m._local;
export const isTombstone = (m: Message) => !!m.is_deleted;

export const canEditMessage = (m: Message, myId?: string) =>
    !!myId && m.sender?.id === myId && !m._local && !m.is_deleted && !!m.content && age(m.created_at) < EDIT_WINDOW_MS;

export const canDeleteForEveryone = (m: Message, myId?: string) =>
    !!myId && m.sender?.id === myId && !m._local && !m.is_deleted && age(m.created_at) < DELETE_FOR_EVERYONE_WINDOW_MS;

/** Every emoji I've reacted with on this message (a user can have several). */
export const myReactions = (m: Message, myId?: string): string[] => reactionsOf(m, myId);
