import { getTimeAgo } from "@/utils/format-date";
import type { ConversationMessage } from "./types";

/** A gap this long between two messages starts a new timeline block with a timestamp. */
export const TIMELINE_GAP_MS = 60 * 60 * 1000;

export const QUICK_REACTIONS = ["❤️", "😂", "😮", "😢", "👍"] as const;

/** Every emoji `userId` has reacted with on this message. */
export const reactionsOf = (m: Pick<ConversationMessage, "reactions">, userId?: string): string[] =>
    (m.reactions ?? []).filter((r) => r.users.some((u) => u.id === userId)).map((r) => r.emoji);

const sameDay = (a: Date, b: Date) =>
    a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate();

export const formatTime = (iso: string) =>
    new Date(iso).toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" });

/** "Today", "Yesterday", "Monday", "Mar 4" or "Mar 4, 2024". */
export function formatDay(iso: string) {
    const d = new Date(iso);
    const now = new Date();
    const yesterday = new Date(now);
    yesterday.setDate(now.getDate() - 1);
    if (sameDay(d, now)) return "Today";
    if (sameDay(d, yesterday)) return "Yesterday";
    const days = (now.getTime() - d.getTime()) / 86_400_000;
    if (days < 7) return d.toLocaleDateString(undefined, { weekday: "long" });
    return d.toLocaleDateString(undefined, {
        month: "short",
        day: "numeric",
        ...(d.getFullYear() !== now.getFullYear() ? { year: "numeric" } : {}),
    });
}

/** Timeline separator label, e.g. "Today 3:45 PM". */
export const formatSeparator = (iso: string) => `${formatDay(iso)} ${formatTime(iso)}`;

/** Full timestamp for menus and dialogs. */
export const formatFull = (iso: string) =>
    new Date(iso).toLocaleString(undefined, {
        year: "numeric",
        month: "short",
        day: "numeric",
        hour: "numeric",
        minute: "2-digit",
    });

/** "Just now", "Yesterday" or "5 minutes ago". */
export const timeAgo = (iso?: string | null) => {
    if (!iso) return "";
    const t = getTimeAgo(iso);
    return t === "Just now" || t === "Yesterday" ? t : `${t} ago`;
};

/** True when `next` (newer) should start a new timeline block after `prev` (older). */
export function startsNewBlock(prev: Pick<ConversationMessage, "created_at"> | undefined, next: Pick<ConversationMessage, "created_at">) {
    if (!prev) return true;
    const a = new Date(prev.created_at);
    const b = new Date(next.created_at);
    return b.getTime() - a.getTime() >= TIMELINE_GAP_MS || !sameDay(a, b);
}
