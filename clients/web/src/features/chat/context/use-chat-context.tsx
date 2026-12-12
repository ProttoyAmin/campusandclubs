import {
    createContext,
    useCallback,
    useContext,
    useMemo,
    useState,
    type Dispatch,
    type SetStateAction,
    type ReactNode
} from "react";
import type { ChatResponse, ChatViewer, Message } from "../http/chat.http";

export type ReplyMessage = Pick<
    Message,
    "id" |
    "sender" |
    "content"
> | null

/** Dialogs opened from a message's actions. Hosted once per chat. */
export type MessageDialog =
    | { type: "seen-by"; message: Message }
    | { type: "delete"; message: Message; forEveryone: boolean };

type ChatContextType = {
    chatId: string;
    chat: ChatResponse | undefined;
    /** me, shaped like a message sender (for optimistic sends / reactions) */
    me: ChatViewer | undefined;
    replying: ReplyMessage;
    setReplying: Dispatch<SetStateAction<ReplyMessage>>;
    dialog: MessageDialog | null;
    /** the message being edited inline (one at a time) */
    editingId: string | null;
    setEditingId: Dispatch<SetStateAction<string | null>>;
    openDialog: (dialog: MessageDialog) => void;
    closeDialog: () => void;
};

const ChatContext = createContext<ChatContextType | null>(null);

export function ChatProvider({
    children,
    chatId,
    chat,
    me,
}: {
    children: ReactNode;
    chatId: string;
    chat?: ChatResponse;
    me?: ChatViewer;
}) {
    const [replying, setReplying] = useState<ReplyMessage>(null);
    const [dialog, setDialog] = useState<MessageDialog | null>(null);
    const [editingId, setEditingId] = useState<string | null>(null);
    const closeDialog = useCallback(() => setDialog(null), []);

    const value: ChatContextType = useMemo(
        () => ({
            chatId,
            chat,
            me,
            replying,
            setReplying,
            dialog,
            editingId,
            setEditingId,
            openDialog: setDialog,
            closeDialog,
        }), [chatId, chat, me, replying, dialog, editingId, closeDialog]);

    return (
        <ChatContext.Provider value={value}>
            {children}
        </ChatContext.Provider>
    );
}

export function useChatContext() {
    const context = useContext(ChatContext);

    if (!context) {
        throw new Error("useChatContext must be used within ChatProvider");
    }

    return context;
}
