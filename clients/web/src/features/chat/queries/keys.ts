import type { ChatFolder } from "../http/chat.http";

/**
 * Chat query keys. The single source of truth: hooks, mutations and the
 * realtime cache handlers (realtime/handlers/chat-cache.ts) all use these.
 *
 *   ["chats"]                        inbox list        ChatResponse[]
 *   ["chats", "pending"]             message requests  ChatResponse[]
 *   ["chats", "archived"]            archived chats    ChatResponse[]
 *   ["chats", "unread"]              nav badge         UnreadTotals
 *   ["chats", chatId]                chat detail       AxiosResponse<ChatResponse>
 *   ["chats", chatId, "messages"]    history           InfiniteData (pages[0] = newest)
 *   ["chats", chatId, "pinned"]      pinned messages   Message[]
 *   ["chats", chatId, "media"]       media page        InfiniteData (messages with attachments)
 *   ["chats", chatId, "outbox"]      client-only       Message[] with _local "sending" | "failed"
 *   ["chats", "seen-by", messageId]  seen-by dialog    SeenByEntry[]
 */
export const chatKeys = {
    /** prefix of every chat key */
    all: () => ["chats"] as const,
    /** inbox list (same key as `all`, matched with exact: true when needed) */
    list: () => ["chats"] as const,
    pending: () => ["chats", "pending"] as const,
    archived: () => ["chats", "archived"] as const,
    unread: () => ["chats", "unread"] as const,
    folder: (folder: ChatFolder) =>
        folder === "requests" ? chatKeys.pending() : folder === "archived" ? chatKeys.archived() : chatKeys.list(),
    detail: (chatId: string) => ["chats", chatId] as const,
    messages: (chatId: string) => ["chats", chatId, "messages"] as const,
    pinned: (chatId: string) => ["chats", chatId, "pinned"] as const,
    media: (chatId: string) => ["chats", chatId, "media"] as const,
    /** client-only: my messages that are sending or failed (survives refetches) */
    outbox: (chatId: string) => ["chats", chatId, "outbox"] as const,
    seenBy: (messageId: string) => ["chats", "seen-by", messageId] as const,
};
