/**
 * Chat feature: every write in one place. Reads live in ../queries.
 *
 * Each mutation updates the cache from the API response (via the shared
 * helpers in realtime/handlers/chat-cache.ts). The socket echoes the same
 * change to my other tabs/devices and to the other participants, and the
 * helpers are idempotent, so applying both is safe.
 */
import { useCallback } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import type { AppError } from "@/settings/app/error";
import type { APIError } from "@/shared/types/response";
import {
    applyChatMe,
    applySeen,
    findCachedChat,
    getCachedMessages,
    getOutbox,
    invalidateChatLists,
    outboxAdd,
    outboxPatch,
    outboxRemove,
    patchChat,
    patchMessage,
    removeChatFromLists,
    removeMessage,
    tombstoneMessage,
    upsertMessage,
} from "@/realtime/handlers/chat-cache";
import { useFeatureMutation, type MutationOverrides } from "@/shared/query/define-mutation";
import { chat } from "../services/chat.service";
import type {
    ChatResponse,
    ChatStartDTO,
    ChatViewer,
    Message,
    MessageSendDTO,
    ReactionSummary,
} from "../http/chat.http";
import { chatKeys } from "../queries/keys";

type Err = AppError<APIError>;
type Data<F extends (...args: never[]) => unknown> = Awaited<ReturnType<F>>;
type ChatFlagVars = { chatId: string; value: boolean };

/* ------------------------------------------------------------------ */
/* Chats                                                               */
/* ------------------------------------------------------------------ */

export function useStartChatMutation(
    overrides?: MutationOverrides<Data<typeof chat.start>, Err, ChatStartDTO>,
) {
    return useFeatureMutation(
        {
            mutationFn: (data: ChatStartDTO) => chat.start(data),
            invalidates: () => [chatKeys.list(), chatKeys.pending()],
        },
        overrides,
    );
}

export function useAcceptChatRequestMutation(
    overrides?: MutationOverrides<Data<typeof chat.accept_pending>, Err, string>,
) {
    return useFeatureMutation(
        {
            mutationFn: (chatId: string) => chat.accept_pending(chatId),
            onSettledCache: (qc, res, chatId) => {
                if (res?.data?.me) applyChatMe(qc, chatId, res.data.me);
                invalidateChatLists(qc);
            },
            invalidates: (_res, chatId) => [chatKeys.detail(chatId)],
        },
        overrides,
    );
}

export function useDeclineChatRequestMutation(
    overrides?: MutationOverrides<Data<typeof chat.decline_pending>, Err, string>,
) {
    return useFeatureMutation(
        {
            mutationFn: (chatId: string) => chat.decline_pending(chatId),
            onSettledCache: (qc, _res, chatId) => {
                removeChatFromLists(qc, chatId);
                qc.removeQueries({ queryKey: chatKeys.detail(chatId) });
            },
        },
        overrides,
    );
}

export function useLeaveChatMutation(
    overrides?: MutationOverrides<Data<typeof chat.leave>, Err, string>,
) {
    return useFeatureMutation(
        {
            mutationFn: (chatId: string) => chat.leave(chatId),
            onSettledCache: (qc, _res, chatId) => {
                removeChatFromLists(qc, chatId);
                qc.removeQueries({ queryKey: chatKeys.detail(chatId) });
            },
        },
        overrides,
    );
}

/** Shared shape for my per-chat flags: the response is the updated chat. */
function useChatStateMutation<TVars extends { chatId: string }>(
    mutationFn: (vars: TVars) => Promise<{ data: ChatResponse }>,
    optimistic?: (vars: TVars) => Partial<NonNullable<ChatResponse["me"]>>,
) {
    const qc = useQueryClient();
    return useMutation<{ data: ChatResponse }, Err, TVars, { before?: ChatResponse["me"] }>({
        mutationFn,
        onMutate: (vars) => {
            const before = findCachedChat(qc, vars.chatId)?.me;
            if (optimistic) applyChatMe(qc, vars.chatId, optimistic(vars));
            return { before };
        },
        onError: (_e, vars, ctx) => {
            if (ctx?.before) applyChatMe(qc, vars.chatId, ctx.before);
        },
        onSuccess: (res, vars) => {
            const updated = res?.data;
            if (!updated) return;
            patchChat(qc, vars.chatId, (c) => ({ ...c, ...updated, last_message: c.last_message ?? updated.last_message }));
            if (updated.me) applyChatMe(qc, vars.chatId, updated.me);
        },
    });
}

export function usePinChatMutation() {
    return useChatStateMutation(
        ({ chatId, value }: ChatFlagVars) => chat.pin(chatId, value),
        ({ value }) => ({ is_pinned: value }),
    );
}

export function useArchiveChatMutation() {
    return useChatStateMutation(
        ({ chatId, value }: ChatFlagVars) => chat.archive(chatId, value),
        ({ value }) => ({ is_archived: value }),
    );
}

/** value=true marks the chat unread, value=false marks it read. */
export function useMarkUnreadMutation() {
    const qc = useQueryClient();
    const m = useChatStateMutation(
        ({ chatId, value }: ChatFlagVars) => chat.markUnread(chatId, value),
        ({ value }) => ({ marked_unread: value }),
    );
    return {
        ...m,
        mutate: (vars: ChatFlagVars) => {
            if (!vars.value) patchChat(qc, vars.chatId, (c) => ({ ...c, unread_count: 0 }));
            m.mutate(vars);
        },
    };
}

/** hours=null mutes until turned back on. */
export function useMuteChatMutation() {
    return useChatStateMutation(
        ({ chatId, hours }: { chatId: string; hours: number | null }) => chat.mute(chatId, hours),
        ({ hours }) => ({
            is_muted: true,
            muted_until: hours ? new Date(Date.now() + hours * 3_600_000).toISOString() : null,
        }),
    );
}

export function useUnmuteChatMutation() {
    return useChatStateMutation(
        ({ chatId }: { chatId: string }) => chat.unmute(chatId),
        () => ({ is_muted: false, muted_until: null }),
    );
}

/**
 * Delete the conversation for me (it comes back if someone sends a new
 * message). Pass {chatId, everyone: true} to delete a group for every member
 * (group admins only).
 */
export function useDeleteChatMutation(
    overrides?: MutationOverrides<Data<typeof chat.remove>, Err, string | { chatId: string; everyone?: boolean }>,
) {
    return useFeatureMutation(
        {
            mutationFn: (vars: string | { chatId: string; everyone?: boolean }) =>
                typeof vars === "string" ? chat.remove(vars) : chat.remove(vars.chatId, !!vars.everyone),
            onSettledCache: (qc, _res, vars) => {
                const chatId = typeof vars === "string" ? vars : vars.chatId;
                removeChatFromLists(qc, chatId);
                qc.removeQueries({ queryKey: chatKeys.detail(chatId) });
            },
        },
        overrides,
    );
}

/** Rename a chat for everyone ("" goes back to the member names). */
export function useRenameChatMutation() {
    return useChatStateMutation(({ chatId, name }: { chatId: string; name: string }) => chat.rename(chatId, name));
}

/** Clear the history for me; the chat stays in the inbox. */
export function useClearChatMutation() {
    const qc = useQueryClient();
    const m = useChatStateMutation(({ chatId }: { chatId: string }) => chat.clear(chatId));
    return {
        ...m,
        mutate: (vars: { chatId: string }, options?: Parameters<typeof m.mutate>[1]) =>
            m.mutate(vars, {
                ...options,
                onSuccess: (...args) => {
                    qc.removeQueries({ queryKey: chatKeys.messages(vars.chatId) });
                    qc.removeQueries({ queryKey: chatKeys.media(vars.chatId) });
                    qc.removeQueries({ queryKey: chatKeys.pinned(vars.chatId) });
                    patchChat(qc, vars.chatId, (c) => ({ ...c, last_message: null, unread_count: 0 }));
                    options?.onSuccess?.(...args);
                },
            }),
    };
}

/* ------------------------------------------------------------------ */
/* Sending (optimistic, idempotent, retryable)                         */
/* ------------------------------------------------------------------ */

/**
 * Payloads of messages that are sending or failed, by client_msg_id, so a
 * failed send can be retried with the same files and the same id (the
 * server de-duplicates on (sender, client_msg_id)).
 */
const pendingSends = new Map<string, MessageSendDTO>();

const newClientMsgId = () =>
    typeof crypto !== "undefined" && "randomUUID" in crypto
        ? crypto.randomUUID()
        : `${Date.now()}-${Math.random().toString(16).slice(2)}`;

function optimisticMessage(chatId: string, me: ChatViewer, dto: Required<Pick<MessageSendDTO, "client_msg_id">> & MessageSendDTO, replyTo: Message["reply_to"]): Message {
    return {
        id: `local:${dto.client_msg_id}`,
        chat: chatId,
        client_msg_id: dto.client_msg_id,
        kind: dto.files?.length ? "media" : "text",
        sender: me,
        content: dto.content,
        reply_to: replyTo,
        created_at: new Date().toISOString(),
        edited_at: null,
        media: (dto.files ?? []).map((file, i) => ({
            id: `local:${dto.client_msg_id}:${i}`,
            url: null,
            status: "uploading",
            mime_type: file.type,
            original_file_name: file.name,
            bytes: file.size,
            width: null,
            height: null,
            duration: null,
            position: i,
            preview_url: URL.createObjectURL(file),
        })),
        reactions: [],
        statuses: [],
        has_user_seen: true,
        _local: "sending",
    };
}

/**
 * Send messages in a chat.
 *  send(dto, replyPreview?)  shows the message right away as "sending"
 *  retry(clientMsgId)        re-sends a failed one with the same id
 *  discard(clientMsgId)      drops a failed one
 */
export function useSendMessage(chatId: string, me: ChatViewer | undefined) {
    const qc = useQueryClient();

    const mutation = useMutation<Data<typeof chat.message>, Err, MessageSendDTO & { client_msg_id: string }>({
        mutationFn: (dto) => chat.message(chatId, dto),
        onSuccess: (res, dto) => {
            pendingSends.delete(dto.client_msg_id);
            const sent = (res?.data as { data?: Message } | undefined)?.data;
            if (sent?.id) upsertMessage(qc, { ...sent, chat: sent.chat ?? chatId }, { currentUserId: me?.id });
            else outboxRemove(qc, chatId, dto.client_msg_id);
        },
        onError: (_err, dto) => {
            outboxPatch(qc, chatId, dto.client_msg_id, { _local: "failed" });
        },
    });

    const send = useCallback(
        (data: MessageSendDTO, replyTo: Message["reply_to"] = null) => {
            if (!me) return;
            const dto = { ...data, client_msg_id: data.client_msg_id ?? newClientMsgId() };
            pendingSends.set(dto.client_msg_id, dto);
            outboxAdd(qc, optimisticMessage(chatId, me, dto, replyTo));
            mutation.mutate(dto);
        },
        [chatId, me, mutation, qc],
    );

    const retry = useCallback(
        (clientMsgId: string) => {
            const dto = pendingSends.get(clientMsgId);
            if (!dto?.client_msg_id) {
                // Payload lost (page reload): the content is still in the outbox entry.
                const local = getOutbox(qc, chatId).find((m) => m.client_msg_id === clientMsgId);
                if (!local) return;
                const fallback = { content: local.content, reply_to: local.reply_to?.id ?? null, client_msg_id: clientMsgId };
                pendingSends.set(clientMsgId, fallback);
                outboxPatch(qc, chatId, clientMsgId, { _local: "sending" });
                mutation.mutate(fallback);
                return;
            }
            outboxPatch(qc, chatId, clientMsgId, { _local: "sending" });
            mutation.mutate({ ...dto, client_msg_id: dto.client_msg_id });
        },
        [chatId, mutation, qc],
    );

    const discard = useCallback(
        (clientMsgId: string) => {
            pendingSends.delete(clientMsgId);
            outboxRemove(qc, chatId, clientMsgId);
        },
        [chatId, qc],
    );

    return { send, retry, discard, isPending: mutation.isPending };
}

/* ------------------------------------------------------------------ */
/* Seen                                                                */
/* ------------------------------------------------------------------ */

/** HTTP fallback for marking a chat seen (the page prefers the socket). */
export function useMarkSeenMutation(chatId: string, currentUserId: string | undefined) {
    const qc = useQueryClient();
    return useMutation<unknown, Err, string | null | undefined>({
        mutationFn: (messageId) => chat.seen(chatId, messageId),
        onMutate: (messageId) => {
            applySeen(
                qc,
                { chat_id: chatId, user_id: currentUserId ?? "", message_id: messageId ?? null, seen_at: new Date().toISOString() },
                currentUserId,
            );
        },
    });
}

/* ------------------------------------------------------------------ */
/* Message actions                                                     */
/* ------------------------------------------------------------------ */

/**
 * Apply one change of mine to a reaction summary list: add `emoji`, or
 * remove it (remove=true). My other emojis are left alone.
 */
export function withMyReaction(
    reactions: ReactionSummary[] = [],
    me: Pick<ChatViewer, "id" | "username">,
    emoji: string,
    remove: boolean,
) {
    const mineAlready = reactions.some((r) => r.emoji === emoji && r.users.some((u) => u.id === me.id));
    if (remove) {
        return reactions
            .map((r) => {
                if (r.emoji !== emoji || !r.users.some((u) => u.id === me.id)) return r;
                const users = r.users.filter((u) => u.id !== me.id);
                return { ...r, users, count: users.length };
            })
            .filter((r) => r.count > 0);
    }
    if (mineAlready) return reactions;
    const hit = reactions.find((r) => r.emoji === emoji);
    if (hit) {
        return reactions.map((r) =>
            r.emoji === emoji ? { ...r, count: r.count + 1, users: [...r.users, { id: me.id, username: me.username }] } : r,
        );
    }
    return [...reactions, { emoji, count: 1, users: [{ id: me.id, username: me.username }] }];
}

/** Add (remove=false) or remove (remove=true) one of my reactions. */
export function useReactMutation(chatId: string, me: ChatViewer | undefined) {
    const qc = useQueryClient();
    return useMutation<Data<typeof chat.react>, Err, { messageId: string; emoji: string; remove: boolean }, { before?: ReactionSummary[] }>({
        mutationFn: ({ messageId, emoji, remove }) => chat.react(messageId, emoji, remove),
        onMutate: ({ messageId, emoji, remove }) => {
            const before = getCachedMessages(qc, chatId).find((m) => m.id === messageId)?.reactions;
            if (me) patchMessage(qc, chatId, messageId, { reactions: withMyReaction(before, me, emoji, remove) });
            return { before };
        },
        onError: (_e, { messageId }, ctx) => {
            patchMessage(qc, chatId, messageId, { reactions: ctx?.before ?? [] });
        },
        onSuccess: (res, { messageId }) => {
            const reactions = res?.data?.data;
            if (Array.isArray(reactions)) patchMessage(qc, chatId, messageId, { reactions });
        },
    });
}

export function useEditMessageMutation(chatId: string) {
    const qc = useQueryClient();
    return useMutation<Data<typeof chat.edit>, Err, { messageId: string; content: string }>({
        mutationFn: ({ messageId, content }) => chat.edit(messageId, content),
        onSuccess: (res) => {
            const msg = (res?.data as { data?: Message } | undefined)?.data;
            if (msg?.id) upsertMessage(qc, { ...msg, chat: msg.chat ?? chatId }, { keepReceipts: true, skipInbox: true });
        },
    });
}

export function useDeleteMessageMutation(chatId: string) {
    const qc = useQueryClient();
    return useMutation<Data<typeof chat.deleteMessage>, Err, { messageId: string; forEveryone: boolean }>({
        mutationFn: ({ messageId, forEveryone }) => chat.deleteMessage(messageId, forEveryone),
        onSuccess: (_res, { messageId, forEveryone }) => {
            if (forEveryone) tombstoneMessage(qc, chatId, messageId);
            else removeMessage(qc, chatId, messageId);
            qc.invalidateQueries({ queryKey: chatKeys.pinned(chatId) });
        },
    });
}

export function usePinMessageMutation(chatId: string) {
    const qc = useQueryClient();
    return useMutation<Data<typeof chat.pinMessage>, Err, { messageId: string; pinned: boolean }>({
        mutationFn: ({ messageId, pinned }) => chat.pinMessage(messageId, pinned),
        onMutate: ({ messageId, pinned }) => patchMessage(qc, chatId, messageId, { is_pinned: pinned }),
        onError: (_e, { messageId, pinned }) => patchMessage(qc, chatId, messageId, { is_pinned: !pinned }),
        onSuccess: (res) => {
            const msg = (res?.data as { data?: Message } | undefined)?.data;
            if (msg?.id) upsertMessage(qc, { ...msg, chat: msg.chat ?? chatId }, { keepReceipts: true, skipInbox: true });
            qc.invalidateQueries({ queryKey: chatKeys.pinned(chatId) });
        },
    });
}

/* ------------------------------------------------------------------ */
/* Preferences                                                         */
/* ------------------------------------------------------------------ */

/**
 * Turn read receipts on/off. Reciprocal: with it off I don't see others'
 * "seen" either, so cached message receipts are refetched.
 */
export function useReadReceiptsMutation(
    overrides?: MutationOverrides<Data<typeof chat.setReadReceipts>, Err, boolean>,
) {
    return useFeatureMutation(
        {
            mutationFn: (enabled: boolean) => chat.setReadReceipts(enabled),
            invalidates: () => [chatKeys.all()],
        },
        overrides,
    );
}
