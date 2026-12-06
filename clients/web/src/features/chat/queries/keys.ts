/** Chat query keys, matching the current useQuery calls in ../hooks exactly. */
export const chatKeys = {
    /** useChats().chats; prefix of every chat key */
    all: () => ["chats"] as const,
    /** useChats().pendingChats */
    pending: () => ["chats", "pending"] as const,
    /** useChat(id).chatDetail */
    detail: (chatId: string) => ["chats", chatId] as const,
    /** useChat(id).messagesData */
    messages: (chatId: string) => ["chats", chatId, "messages"] as const,
};
