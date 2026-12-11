/**
 * @deprecated Kept only so old imports still resolve. Use:
 *   reads   -> features/chat/queries   (useChatList, useChatDetail, useChatMessages, useUnreadTotals, useSeenBy)
 *   writes  -> features/chat/mutations (useSendMessage, useStartChatMutation, useAcceptChatRequestMutation, ...)
 * Nothing in the app imports this file any more; it can be deleted.
 */
export * from "../queries";
export * from "../mutations";
