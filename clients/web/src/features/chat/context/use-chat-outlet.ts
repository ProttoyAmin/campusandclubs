import { useOutletContext } from 'react-router-dom';
import type { ChatFolder, ChatResponse } from '../http/chat.http';
import type { AppError } from "@/settings/app/error";

export type ChatOutletContext = {
    chats: ChatResponse[] | undefined;
    chatError?: AppError<unknown>;
    isLoading: boolean;
    folder?: ChatFolder;
};

/** Provided by layouts/chat/chat-layout.tsx. Reply state lives in ChatContext. */
export type ChatDetailOutletContext = {
    chat: ChatResponse | undefined;
    chatError?: AppError<unknown> | Error | null;
    isLoading: boolean;
};

export const useDMOutlet = () => {
    return useOutletContext<ChatDetailOutletContext>();
};

export const useChatOutlet = () => {
    const context = useOutletContext<ChatOutletContext>();
    return context ?? { chats: [], isLoading: false };
};
