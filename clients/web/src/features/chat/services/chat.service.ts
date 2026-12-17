import { chatHttp, type ChatFolder, type ChatStartDTO, type MessageSendDTO } from "../http/chat.http";

class ChatService {
    chatClient = chatHttp;

    // ---- chats ---------------------------------------------------------
    list(folder: ChatFolder = "inbox") { return this.chatClient.getChatList(folder); }
    get(chatId: string) { return this.chatClient.getChatById(chatId); }
    unread() { return this.chatClient.getUnread(); }
    start(data: ChatStartDTO) { return this.chatClient.getChatStart(data); }
    pending() { return this.chatClient.getPendingChat(); }
    accept_pending(chatId: string) { return this.chatClient.acceptPendingChat(chatId); }
    decline_pending(chatId: string) { return this.chatClient.declinePendingChat(chatId); }
    leave(chatId: string) { return this.chatClient.leaveChat(chatId); }
    pin(chatId: string, value: boolean) { return this.chatClient.pinChat(chatId, value); }
    archive(chatId: string, value: boolean) { return this.chatClient.archiveChat(chatId, value); }
    markUnread(chatId: string, value: boolean) { return this.chatClient.markUnread(chatId, value); }
    mute(chatId: string, hours: number | null) { return this.chatClient.muteChat(chatId, hours); }
    unmute(chatId: string) { return this.chatClient.unmuteChat(chatId); }
    remove(chatId: string, everyone = false) { return this.chatClient.deleteChat(chatId, everyone); }
    rename(chatId: string, name: string) { return this.chatClient.renameChat(chatId, name); }
    clear(chatId: string) { return this.chatClient.clearChat(chatId); }

    // ---- messages ------------------------------------------------------
    messages(chatId: string, cursor?: string | null) { return this.chatClient.getChatInbox(chatId, cursor); }
    media(chatId: string, cursor?: string | null) { return this.chatClient.getChatMedia(chatId, cursor); }
    pinned(chatId: string) { return this.chatClient.getPinnedMessages(chatId); }
    message(chatId: string, data: MessageSendDTO) { return this.chatClient.sendMessage(chatId, data); }
    seen(chatId: string, messageId?: string | null) { return this.chatClient.markSeen(chatId, messageId); }
    edit(messageId: string, content: string) { return this.chatClient.editMessage(messageId, content); }
    deleteMessage(messageId: string, forEveryone: boolean) { return this.chatClient.deleteMessage(messageId, forEveryone); }
    pinMessage(messageId: string, pinned: boolean) { return this.chatClient.pinMessage(messageId, pinned); }
    react(messageId: string, emoji: string | null, remove = false) { return this.chatClient.react(messageId, emoji, remove); }
    seenBy(messageId: string) { return this.chatClient.seenBy(messageId); }
    setReadReceipts(enabled: boolean) { return this.chatClient.setReadReceipts(enabled); }
}

export const chat = new ChatService();
