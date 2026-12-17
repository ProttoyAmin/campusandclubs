import { BaseClient, endpoints } from "@/settings/api";
import type { UserMinimal } from "@campus/api";
import type { AxiosResponse, AxiosInstance } from "axios";
import type { ConversationMedia, ReactionSummary } from "@/shared/components/conversation/types";

/* ------------------------------------------------------------------ */
/* Types (mirror apps/realtime/serializers/chat/chat_serializers.py)   */
/* ------------------------------------------------------------------ */
/** id/username are null for a disabled or deleted account ("Unavailable account"). */
export type ChatUser = Pick<UserMinimal, "id" | "username"> & {
    name?: string | null;
    avatar?: string | null;
    status?: string | null;
    is_unavailable?: boolean;
};

/** The signed-in user as a ChatUser: always has an id and username. */
export type ChatViewer = ChatUser & { id: string; username: string };

export type ChatParticipant = {
    id: string;
    user: UserMinimal;
    status: "pending" | "accepted" | "declined" | "left" | "removed" | "blocked" | string;
    is_admin?: boolean;
    is_owner?: boolean;
    joined_at: string;
    left_at: string | null;
};

/** My personal state for a chat (only present when the API knows who I am). */
export type ChatMe = {
    status: ChatParticipant["status"];
    is_admin?: boolean;
    is_owner?: boolean;
    is_pinned: boolean;
    is_muted: boolean;
    muted_until: string | null;
    is_archived: boolean;
    marked_unread: boolean;
    last_read_at?: string | null;
    cleared_at?: string | null;
};

export type ChatResponse = {
    id: string;
    type: "DIRECT" | "GROUP" | "CLUB" | string;
    name: string;
    participants: ChatParticipant[];
    created_at: string;
    last_message_at?: string | null;
    last_message: Message | null;
    unread_count?: number;
    me?: ChatMe | null;
};

export type ChatFolder = "inbox" | "requests" | "archived";

export type MessageStatusEntry = {
    id: string | number;
    message: string;
    user: ChatUser;
    status: "sent" | "delivered" | "seen" | string;
    seen_at?: string | null;
};

/** Same shape as the conversation kit's media (shared/components/conversation). */
export type MessageMedia = ConversationMedia;

export type { ReactionSummary };

export type ReplyPreview = {
    id: string;
    kind?: string;
    sender: ChatUser;
    content: string;
    is_deleted?: boolean;
    is_encrypted?: boolean;
    created_at?: string;
};

/** Client-only send state for optimistic messages. */
export type LocalSendState = "sending" | "failed";

export type Message = {
    id: string;
    chat: string;
    client_msg_id?: string | null;
    kind?: "text" | "media" | "system" | string;
    sender: ChatUser;
    content: string;
    reply_to: ReplyPreview | null;
    created_at: string;
    edited_at: string | null;
    is_deleted?: boolean;
    deleted_mode?: "NONE" | "FOR_ME" | "FOR_EVERYONE" | string;
    is_pinned?: boolean;
    pinned_at?: string | null;
    pinned_by?: ChatUser | null;
    is_encrypted?: boolean;
    encryption?: Record<string, unknown> | null;
    media?: MessageMedia[];
    reactions?: ReactionSummary[];
    statuses?: MessageStatusEntry[];
    has_user_seen: boolean;
    /** client-only */
    _local?: LocalSendState;
};

export type MessageListResponse = {
    data: Message[];
    message: string;
    success?: boolean;
    status?: string;
};

export type UnreadTotals = { chats: number; messages: number; requests: number };

export type SeenByEntry = { user: ChatUser; seen_at: string };

export type ChatStartDTO = {
    participant_ids: string[];
    content: string;
};

export type MessageSendDTO = {
    reply_to: string | null;
    content: string;
    client_msg_id?: string;
    files?: File[];
};

export type MuteDTO = { hours: number | null } | { muted: false };

export const MESSAGES_PAGE_SIZE = 30;

/* ------------------------------------------------------------------ */
/* HTTP                                                                */
/* ------------------------------------------------------------------ */
class ChatHttp extends BaseClient<ChatResponse, any, any> {
    constructor(client?: AxiosInstance) {
    super(endpoints.v1.realtime.base, client);
  }

    // ---- chats ---------------------------------------------------------
    async getChatList(folder: ChatFolder = "inbox"): Promise<AxiosResponse<ChatResponse[]>> {
        return this.client.get<ChatResponse[]>(`${this.endpoint}chats/`, { params: { folder } });
    }

    async getChatById(chatId: string): Promise<AxiosResponse<ChatResponse>> {
        return this.client.get<ChatResponse>(`${this.endpoint}chats/${chatId}/`);
    }

    async getUnread(): Promise<UnreadTotals> {
        const response = await this.client.get<UnreadTotals>(`${this.endpoint}chats/unread/`);
        return response.data;
    }

    async getChatStart(data: ChatStartDTO) {
        return this.client.post(`${this.endpoint}chats/start/`, data);
    }

    async getPendingChat() {
        const response = await this.client.get<ChatResponse[]>(`${this.endpoint}chats/requests/`);
        return response.data;
    }

    async acceptPendingChat(chatId: string) {
        return this.client.post<ChatResponse>(`${this.endpoint}chats/${chatId}/accept/`);
    }

    async declinePendingChat(chatId: string) {
        return this.client.post(`${this.endpoint}chats/${chatId}/decline/`);
    }

    async leaveChat(chatId: string) {
        return this.client.post(`${this.endpoint}chats/${chatId}/leave/`);
    }

    async pinChat(chatId: string, value: boolean) {
        return this.client.post<ChatResponse>(`${this.endpoint}chats/${chatId}/pin/`, { value });
    }

    async archiveChat(chatId: string, value: boolean) {
        return this.client.post<ChatResponse>(`${this.endpoint}chats/${chatId}/archive/`, { value });
    }

    /** value=true: mark unread, value=false: mark read */
    async markUnread(chatId: string, value: boolean) {
        return this.client.post<ChatResponse>(`${this.endpoint}chats/${chatId}/unread/`, { value });
    }

    /** hours=null mutes until turned back on */
    async muteChat(chatId: string, hours: number | null) {
        return this.client.post<ChatResponse>(`${this.endpoint}chats/${chatId}/mute/`, { hours });
    }

    async unmuteChat(chatId: string) {
        return this.client.delete<ChatResponse>(`${this.endpoint}chats/${chatId}/mute/`);
    }

    /** Delete the conversation for me, or (group admins, everyone=true) for every member. */
    async deleteChat(chatId: string, everyone = false) {
        return this.client.delete(`${this.endpoint}chats/${chatId}/`, {
            params: everyone ? { everyone: true } : undefined,
        });
    }

    /** Rename for everyone; an empty name goes back to the member names. */
    async renameChat(chatId: string, name: string) {
        return this.client.patch<ChatResponse>(`${this.endpoint}chats/${chatId}/`, { name });
    }

    /** Clear the history for me; the chat stays in the inbox. */
    async clearChat(chatId: string) {
        return this.client.post<ChatResponse>(`${this.endpoint}chats/${chatId}/clear/`);
    }

    // ---- messages ------------------------------------------------------
    async getChatInbox(chatId: string, cursor?: string | null, limit = MESSAGES_PAGE_SIZE) {
        return this.client.get<MessageListResponse>(`${this.endpoint}chats/${chatId}/messages/`, {
            params: { limit, ...(cursor ? { cursor } : {}) },
        });
    }

    /** Messages with attachments only (the chat's media page), newest first. */
    async getChatMedia(chatId: string, cursor?: string | null, limit = MESSAGES_PAGE_SIZE) {
        return this.client.get<MessageListResponse>(`${this.endpoint}chats/${chatId}/messages/`, {
            params: { limit, kind: "media", ...(cursor ? { cursor } : {}) },
        });
    }

    async getPinnedMessages(chatId: string) {
        return this.client.get<MessageListResponse>(`${this.endpoint}chats/${chatId}/messages/pinned/`);
    }

    async sendMessage(chatId: string, data: MessageSendDTO) {
        const url = `${this.endpoint}chats/${chatId}/messages/send/`;
        if (data.files && data.files.length > 0) {
            const form = new FormData();
            form.append("content", data.content ?? "");
            if (data.reply_to) form.append("reply_to", data.reply_to);
            if (data.client_msg_id) form.append("client_msg_id", data.client_msg_id);
            data.files.forEach((file) => form.append("files", file));
            return this.client.post(url, form, { headers: { "Content-Type": "multipart/form-data" } });
        }
        const { files: _files, ...json } = data;
        return this.client.post(url, json);
    }

    async markSeen(chatId: string, messageId?: string | null) {
        return this.client.post(`${this.endpoint}chats/${chatId}/messages/seen/`, messageId ? { message_id: messageId } : {});
    }

    async editMessage(messageId: string, content: string) {
        return this.client.patch(`${this.endpoint}messages/${messageId}/`, { content });
    }

    async deleteMessage(messageId: string, forEveryone: boolean) {
        return this.client.delete(`${this.endpoint}messages/${messageId}/`, { params: { for_everyone: forEveryone } });
    }

    async pinMessage(messageId: string, pinned: boolean) {
        return this.client.post(`${this.endpoint}messages/${messageId}/pin/`, { pinned });
    }

    /**
     * Add (remove=false) or remove (remove=true) one of my reactions. A user can
     * have several different emojis on a message. remove with emoji=null clears all of mine.
     */
    async react(messageId: string, emoji: string | null, remove = false) {
        const url = `${this.endpoint}messages/${messageId}/reactions/`;
        if (remove) {
            return this.client.delete<{ data: ReactionSummary[] }>(url, { params: emoji ? { emoji } : {} });
        }
        return this.client.post<{ data: ReactionSummary[] }>(url, { emoji });
    }

    async seenBy(messageId: string) {
        const response = await this.client.get<{ data: SeenByEntry[] }>(`${this.endpoint}messages/${messageId}/seen-by/`);
        return response.data.data;
    }

    // ---- privacy (accounts app: PATCH me/privacy/) --------------------------
    async setReadReceipts(enabled: boolean) {
        return this.client.patch(`${endpoints.v1.account.base}me/privacy/`, { read_receipts: enabled });
    }
}

export const chatHttp = new ChatHttp();
