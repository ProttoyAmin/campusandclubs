import { useQuery, useMutation, useInfiniteQuery, useQueryClient } from "@tanstack/react-query";
import { chat } from "../services/chat.service";
import type { ChatStartDTO, Message, MessageSendDTO } from "../http/chat.http";
import type { AppError } from "@/settings/app/error";
import { socket } from "@/realtime/socket-client";
import { upsertMessage } from "@/realtime/handlers/chat-cache";


export const useChats = () => {
  const queryClient = useQueryClient();
    const chats = useQuery({
        queryKey: ["chats"],
        queryFn: () => chat.list(),
    })

    const startChat = useMutation({
        mutationFn: (data: ChatStartDTO) => chat.start(data),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["chats"],
            })
        }
    })

    const pendingChats = useQuery({
        queryKey: ["chats", "pending"],
        queryFn: () => chat.pending(),
    })

    return {
        chats,
        startChat,
        pendingChats
    }
}

export const useChat = (chat_id: string) => {
  const queryClient = useQueryClient();

    const chatDetail = useQuery({
        queryKey: ["chats", chat_id],
        queryFn: () => chat.get(chat_id),
    })

    const messagesData = useQuery({
        queryKey: ["chats", chat_id, "messages"],
        queryFn: () => chat.messages(chat_id),
    })

    const messageSend = useMutation({
        mutationFn: (data: MessageSendDTO) => chat.message(chat_id, data),
        onSuccess: (res) => {
            // Show the sent message right away. The server also echoes it back over
            // the socket as "chat:message"; upsertMessage de-dupes by id.
            const sent = (res?.data as { data?: Message } | undefined)?.data;
            if (sent?.id) upsertMessage(queryClient, { ...sent, chat: sent.chat ?? chat_id });
            else if (!socket.isOpen) queryClient.invalidateQueries({ queryKey: ["chats", chat_id, "messages"] });
        },
    })

    const acceptPendingChat = useMutation({
        mutationFn: (chatId: string) => chat.accept_pending(chatId),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["chats", chat_id, "messages"],
            })
            queryClient.invalidateQueries({
                queryKey: ["chats"],
            })
            queryClient.invalidateQueries({
                queryKey: ["chats", "pending"],
            })
        }
    })

    const declinePendingChat = useMutation({
        mutationFn: (chatId: string) => chat.decline_pending(chatId),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["chats", chat_id, "messages"],
            })
            queryClient.invalidateQueries({
                queryKey: ["chats"],
            })
        }
    })

    const leaveChat = useMutation({
        mutationFn: (chatId: string) => chat.leave(chatId),
        onSuccess: () => {
            queryClient.invalidateQueries({
                queryKey: ["chats", "pending"],
            })
        }
    })

    return {
        chatDetail,
        messagesData,
        messageSend,
        acceptPendingChat,
        declinePendingChat,
        leaveChat
    }
}