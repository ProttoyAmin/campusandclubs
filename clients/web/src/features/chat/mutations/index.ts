/**
 * Chat feature: every write in one place.
 *
 * MIGRATION TRACK — old hook (still in ../hooks, still used) -> new hook -> callers
 *  useChats().startChat              -> useStartChatMutation
 *      features/chat/pages/new-chat.tsx
 *  useChat(id).messageSend           -> useSendMessageMutation(id)
 *      features/chat/pages/chat.tsx
 *  useChat(id).acceptPendingChat     -> useAcceptChatRequestMutation(), mutate(chatId)
 *  useChat(id).declinePendingChat    -> useDeclineChatRequestMutation(), mutate(chatId)
 *  useChat(id).leaveChat             -> useLeaveChatMutation(), mutate(chatId)
 *      layouts/chat/chat-layout.tsx, features/chat/pages/chat-requests.tsx
 */
import type { AppError } from "@/settings/app/error";
import type { APIError } from "@/shared/types/response";
import { socket } from "@/realtime/socket-client";
import { upsertMessage } from "@/realtime/handlers/chat-cache";
import { useFeatureMutation, type MutationOverrides } from "@/shared/query/define-mutation";
import { chat } from "../services/chat.service";
import type { ChatStartDTO, Message, MessageSendDTO } from "../http/chat.http";
import { chatKeys } from "../queries/keys";

type Err = AppError<APIError>;
type Data<F extends (...args: never[]) => unknown> = Awaited<ReturnType<F>>;

export function useStartChatMutation(
    overrides?: MutationOverrides<Data<typeof chat.start>, Err, ChatStartDTO>,
) {
    return useFeatureMutation(
        {
            mutationFn: (data: ChatStartDTO) => chat.start(data),
            invalidates: () => [chatKeys.all()],
        },
        overrides,
    );
}

/**
 * Send a message. The sent message is written straight into the cache; the
 * socket echo is de-duplicated by id. Only refetches when there was no
 * message in the response and the socket is down.
 */
export function useSendMessageMutation(
    chatId: string,
    overrides?: MutationOverrides<Data<typeof chat.message>, Err, MessageSendDTO>,
) {
    return useFeatureMutation(
        {
            mutationFn: (data: MessageSendDTO) => chat.message(chatId, data),
            onSettledCache: (queryClient, res) => {
                const sent = (res?.data as { data?: Message } | undefined)?.data;
                if (sent?.id) upsertMessage(queryClient, { ...sent, chat: sent.chat ?? chatId });
            },
            invalidates: (res) => {
                const sent = (res?.data as { data?: Message } | undefined)?.data;
                return !sent?.id && !socket.isOpen ? [chatKeys.messages(chatId)] : [];
            },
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
            // ["chats"] also covers ["chats", "pending"] and this chat's messages.
            invalidates: () => [chatKeys.all()],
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
            invalidates: () => [chatKeys.all()],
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
            onSettledCache: (queryClient, _data, chatId) =>
                queryClient.removeQueries({ queryKey: chatKeys.detail(chatId) }),
            invalidates: () => [chatKeys.all()],
        },
        overrides,
    );
}
