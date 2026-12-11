import { useCallback, useMemo } from "react";
import {
    Copy01Icon,
    Delete02Icon,
    PencilEdit02Icon,
    Pin02Icon,
    PinOffIcon,
    RefreshIcon,
    ReplyIcon,
    Cancel01Icon,
    ViewIcon,
} from "@hugeicons/core-free-icons";
import { toast } from "design/components/ui/toast";
import { compactSections, type MenuSection } from "@/shared/components/action-menu";
import type { MessageActionsModel } from "@/shared/components/conversation";
import type { Message } from "../../http/chat.http";
import { useChatContext } from "../../context/use-chat-context";
import { usePinMessageMutation, useReactMutation, useSendMessage } from "../../mutations";
import { canDeleteForEveryone, canEditMessage, formatFull, myReactions } from "../../utils";

export type ChatMessageActions = MessageActionsModel & { isOwn: boolean };

/**
 * Everything a message can do, described once. The hover toolbar (desktop),
 * the "more" dropdown and the long-press context menu (mobile) all render
 * these same sections.
 */
export function useMessageActions(message: Message): ChatMessageActions {
    const { chatId, me, setReplying, openDialog, setEditingId } = useChatContext();
    const react = useReactMutation(chatId, me);
    const pin = usePinMessageMutation(chatId);
    const { retry, discard } = useSendMessage(chatId, me);

    const myId = me?.id;
    const isOwn = message.sender?.id === myId;
    const mine = useMemo(() => myReactions(message, myId), [message, myId]);

    /** Toggle one emoji of mine; my other reactions stay (like Discord). */
    const onReact = useCallback(
        (emoji: string) => react.mutate({ messageId: message.id, emoji, remove: mine.includes(emoji) }),
        [react, message.id, mine],
    );

    const onReply = useCallback(
        () => setReplying({ id: message.id, content: message.content, sender: message.sender }),
        [setReplying, message.id, message.content, message.sender],
    );

    const sections: MenuSection[] = useMemo(() => {
        // Sending / failed: only retry or discard.
        if (message._local) {
            const cid = message.client_msg_id ?? "";
            return compactSections([
                {
                    id: "local",
                    label: message._local === "failed" ? "Not sent" : "Sending…",
                    items: message._local === "failed"
                        ? [
                            { id: "retry", label: "Retry", icon: RefreshIcon, onSelect: () => retry(cid) },
                            { id: "discard", label: "Discard", icon: Cancel01Icon, variant: "destructive", onSelect: () => discard(cid) },
                        ]
                        : [],
                },
            ]);
        }

        const meta = {
            id: "meta",
            label: `${isOwn ? "You" : `@${message.sender?.username}`} · ${formatFull(message.created_at)}`,
            items: [],
        };

        // Deleted for everyone: nothing to act on but hiding it.
        if (message.is_deleted) {
            return compactSections([
                meta,
                {
                    id: "danger",
                    items: [{
                        id: "delete-me", label: "Delete for me", icon: Delete02Icon, variant: "destructive",
                        onSelect: () => openDialog({ type: "delete", message, forEveryone: false }),
                    }],
                },
            ]);
        }

        return compactSections([
            meta,
            {
                id: "main",
                items: [
                    { id: "reply", label: "Reply", icon: ReplyIcon, onSelect: onReply },
                    ...(isOwn
                        ? [{ id: "seen-by", label: "Seen by", icon: ViewIcon, onSelect: () => openDialog({ type: "seen-by", message }) }]
                        : []),
                    ...(canEditMessage(message, myId)
                        ? [{ id: "edit", label: "Edit", icon: PencilEdit02Icon, onSelect: () => setEditingId(message.id) }]
                        : []),
                    {
                        id: "pin",
                        label: message.is_pinned ? "Unpin" : "Pin",
                        icon: message.is_pinned ? PinOffIcon : Pin02Icon,
                        onSelect: () => pin.mutate({ messageId: message.id, pinned: !message.is_pinned }),
                    },
                    // Forward: reserved for later.
                    ...(message.content && !message.is_encrypted
                        ? [{
                            id: "copy", label: "Copy text", icon: Copy01Icon,
                            onSelect: () => {
                                void navigator.clipboard?.writeText(message.content);
                                toast.add({ title: "Copied" });
                            },
                        }]
                        : []),
                ],
            },
            {
                id: "danger",
                items: [
                    {
                        id: "delete-me", label: "Delete for me", icon: Delete02Icon, variant: "destructive",
                        onSelect: () => openDialog({ type: "delete", message, forEveryone: false }),
                    },
                    ...(canDeleteForEveryone(message, myId)
                        ? [{
                            id: "delete-all", label: "Delete for everyone", icon: Delete02Icon, variant: "destructive" as const,
                            onSelect: () => openDialog({ type: "delete", message, forEveryone: true }),
                        }]
                        : []),
                ],
            },
        ]);
    }, [message, isOwn, myId, onReply, openDialog, setEditingId, pin, retry, discard]);

    return {
        sections,
        isOwn,
        myReactions: mine,
        onReact,
        onReply: message._local || message.is_deleted ? undefined : onReply,
        canReact: !message._local && !message.is_deleted,
        retry: () => {
            if (message.client_msg_id) retry(message.client_msg_id);
        },
        discard: () => {
            if (message.client_msg_id) discard(message.client_msg_id);
        },
    };
}
