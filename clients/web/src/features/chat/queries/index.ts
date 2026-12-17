/**
 * Chat feature: every read in one place. Writes live in ../mutations.
 */
import { useMemo } from "react";
import { useInfiniteQuery, useQuery, useQueryClient } from "@tanstack/react-query";
import { chat } from "../services/chat.service";
import { MESSAGES_PAGE_SIZE, type ChatFolder, type Message } from "../http/chat.http";
import { chatKeys } from "./keys";

export { chatKeys };

/** A chat list folder: inbox, requests or archived. Always a plain array. */
export function useChatList(folder: ChatFolder = "inbox", options: { enabled?: boolean } = {}) {
    return useQuery({
        queryKey: chatKeys.folder(folder),
        queryFn: async () => {
            if (folder === "requests") return chat.pending();
            const res = await chat.list(folder);
            return res.data;
        },
        enabled: options.enabled ?? true,
    });
}

/** Totals for the nav badge: {chats, messages, requests}. */
export function useUnreadTotals(enabled = true) {
    return useQuery({
        queryKey: chatKeys.unread(),
        queryFn: () => chat.unread(),
        enabled,
        staleTime: 30_000,
    });
}

export function useChatDetail(chatId: string | undefined) {
    return useQuery({
        queryKey: chatKeys.detail(chatId ?? ""),
        queryFn: () => chat.get(chatId!),
        enabled: !!chatId,
    });
}

/**
 * Message history, newest first. pages[0] is the newest page; "load previous
 * messages" fetches the next page (older messages) using the oldest id as cursor.
 */
export function useChatMessages(chatId: string | undefined) {
    const query = useInfiniteQuery({
        queryKey: chatKeys.messages(chatId ?? ""),
        queryFn: ({ pageParam }) => chat.messages(chatId!, pageParam),
        initialPageParam: null as string | null,
        getNextPageParam: (lastPage) => {
            const list = lastPage?.data?.data ?? [];
            return list.length >= MESSAGES_PAGE_SIZE ? list[list.length - 1].id : undefined;
        },
        enabled: !!chatId,
    });

    const outbox = useOutbox(chatId);

    /** Server messages + my sending/failed ones, newest first, de-duplicated. */
    const messages = useMemo(() => {
        const server = query.data?.pages.flatMap((p) => p?.data?.data ?? []) ?? [];
        const seen = new Set(server.map((m) => m.client_msg_id).filter(Boolean));
        const local = outbox.filter((m) => !seen.has(m.client_msg_id));
        return [...local, ...server];
    }, [query.data, outbox]);

    return { ...query, messages };
}

/** Messages with attachments, newest first (the chat's media page). */
export function useChatMedia(chatId: string | undefined) {
    const query = useInfiniteQuery({
        queryKey: chatKeys.media(chatId ?? ""),
        queryFn: ({ pageParam }) => chat.media(chatId!, pageParam),
        initialPageParam: null as string | null,
        getNextPageParam: (lastPage) => {
            const list = lastPage?.data?.data ?? [];
            return list.length >= MESSAGES_PAGE_SIZE ? list[list.length - 1].id : undefined;
        },
        enabled: !!chatId,
    });
    const messages = useMemo(() => query.data?.pages.flatMap((p) => p?.data?.data ?? []) ?? [], [query.data]);
    return { ...query, messages };
}

/** Client-only outbox (sending / failed messages). Never hits the network. */
export function useOutbox(chatId: string | undefined): Message[] {
    const qc = useQueryClient();
    const key = chatKeys.outbox(chatId ?? "");
    const { data } = useQuery({
        queryKey: key,
        queryFn: () => qc.getQueryData<Message[]>(key) ?? [],
        initialData: [] as Message[],
        staleTime: Infinity,
        gcTime: Infinity,
        enabled: !!chatId,
    });
    return data ?? [];
}

export function usePinnedMessages(chatId: string | undefined, enabled = true) {
    return useQuery({
        queryKey: chatKeys.pinned(chatId ?? ""),
        queryFn: async () => (await chat.pinned(chatId!)).data.data,
        enabled: !!chatId && enabled,
    });
}

/** Who has seen a message (for the "Seen by" dialog). */
export function useSeenBy(messageId: string | null | undefined) {
    return useQuery({
        queryKey: chatKeys.seenBy(messageId ?? ""),
        queryFn: () => chat.seenBy(messageId!),
        enabled: !!messageId,
    });
}
