/**
 * Shapes the conversation UI kit works with. Any feature that shows messages
 * (DMs, club text zones, event chats, comments...) maps its data to these, or
 * just uses a type that already has these fields (chat's Message does).
 */
import type { MenuSection } from "../action-menu";

/** id/username are null for a disabled or deleted account ("Unavailable account"). */
export type ConversationUser = {
    id: string | null;
    username: string | null;
    name?: string | null;
    avatar?: string | null;
    is_unavailable?: boolean;
};

export type ReactionSummary = {
    emoji: string;
    count: number;
    users: { id: string; username: string }[];
};

export type ConversationMedia = {
    id: string;
    url: string | null;
    status: "pending" | "uploading" | "ready" | "failed" | string;
    mime_type: string;
    original_file_name: string;
    bytes: number | null;
    width: number | null;
    height: number | null;
    duration: number | null;
    position: number;
    /** client-only: object URL for a file that is still uploading */
    preview_url?: string;
};

export type ConversationMessage = {
    id: string;
    client_msg_id?: string | null;
    sender: ConversationUser;
    content: string;
    created_at: string;
    edited_at?: string | null;
    reply_to?: { id: string; content: string } | null;
    is_deleted?: boolean;
    is_pinned?: boolean;
    is_encrypted?: boolean;
    media?: ConversationMedia[];
    reactions?: ReactionSummary[];
    /** client-only send state */
    _local?: "sending" | "failed";
};

/**
 * What a message can do, built by the feature (it owns the mutations) and
 * rendered by the kit: hover toolbar, "more" dropdown and long-press menu.
 */
export type MessageActionsModel = {
    /** menu items (see shared/components/action-menu) */
    sections: MenuSection[];
    /** emojis I've reacted with */
    myReactions: string[];
    /** toggle one emoji for me */
    onReact: (emoji: string) => void;
    canReact: boolean;
    /** omit to hide the reply button */
    onReply?: () => void;
    /** for a failed optimistic message */
    retry?: () => void;
    discard?: () => void;
};
