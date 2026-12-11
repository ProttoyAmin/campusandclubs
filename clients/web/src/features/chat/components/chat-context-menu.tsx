import { useMemo, useState } from "react";
import {
    ContextMenu,
    ContextMenuContent,
    ContextMenuTrigger,
} from "design/components/ui/context-menu";
import {
    AlertDialog,
    AlertDialogAction,
    AlertDialogCancel,
    AlertDialogContent,
    AlertDialogDescription,
    AlertDialogFooter,
    AlertDialogHeader,
    AlertDialogTitle,
} from "design/components/ui/alert-dialog";
import {
    Archive02Icon,
    BellOffIcon,
    Delete02Icon,
    LinkSquare01Icon,
    MessageDone02Icon,
    MessageNotification02Icon,
    Notification01Icon,
    Pin02Icon,
    PinOffIcon,
    Unarchive03Icon,
} from "@hugeicons/core-free-icons";
import { ContextMenuActions, compactSections, type MenuSection } from "@/shared/components/action-menu";
import { paths } from "@/settings/routes";
import type { ChatFolder, ChatResponse } from "../http/chat.http";
import {
    useArchiveChatMutation,
    useDeleteChatMutation,
    useMarkUnreadMutation,
    useMuteChatMutation,
    usePinChatMutation,
    useUnmuteChatMutation,
} from "../mutations";

export type ContextMenuProps = {
    chat: ChatResponse;
    folder?: ChatFolder;
    children?: React.ReactNode;
    trigger?: React.ReactNode;
    className?: string;
}

export const MUTE_OPTIONS: { label: string; hours: number | null }[] = [
    { label: "For 1 hour", hours: 1 },
    { label: "For 8 hours", hours: 8 },
    { label: "For 24 hours", hours: 24 },
    { label: "For 1 week", hours: 24 * 7 },
    { label: "Until I turn it back on", hours: null },
];

export const isChatUnread = (chat: ChatResponse) => (chat.unread_count ?? 0) > 0 || !!chat.me?.marked_unread;

/** Pin, mute, archive, mark read/unread and delete for one chat. */
export function useChatListActions(chat: ChatResponse, folder: ChatFolder, onDelete: () => void) {
    const pin = usePinChatMutation();
    const archive = useArchiveChatMutation();
    const markUnread = useMarkUnreadMutation();
    const mute = useMuteChatMutation();
    const unmute = useUnmuteChatMutation();

    return useMemo<MenuSection[]>(() => {
        const me = chat.me;
        const unread = isChatUnread(chat);
        const isRequest = folder === "requests" || me?.status === "pending";

        return compactSections([
            {
                id: "main",
                items: [
                    {
                        id: "open-tab", label: "Open in a new tab", icon: LinkSquare01Icon,
                        onSelect: () => window.open(paths.private.chat.folderInbox(folder, chat.id), "_blank", "noopener"),
                    },
                    {
                        id: "read",
                        label: unread ? "Mark as read" : "Mark as unread",
                        icon: unread ? MessageDone02Icon : MessageNotification02Icon,
                        onSelect: () => markUnread.mutate({ chatId: chat.id, value: !unread }),
                    },
                    ...(!isRequest
                        ? [
                            {
                                id: "pin",
                                label: me?.is_pinned ? "Unpin" : "Pin",
                                icon: me?.is_pinned ? PinOffIcon : Pin02Icon,
                                onSelect: () => pin.mutate({ chatId: chat.id, value: !me?.is_pinned }),
                            },
                            me?.is_muted
                                ? {
                                    id: "unmute", label: "Unmute", icon: Notification01Icon,
                                    onSelect: () => unmute.mutate({ chatId: chat.id }),
                                }
                                : {
                                    id: "mute", label: "Mute conversation", icon: BellOffIcon,
                                    submenu: MUTE_OPTIONS.map((o) => ({
                                        id: `mute-${o.hours ?? "forever"}`,
                                        label: o.label,
                                        onSelect: () => mute.mutate({ chatId: chat.id, hours: o.hours }),
                                    })),
                                },
                            {
                                id: "archive",
                                label: me?.is_archived ? "Unarchive" : "Archive",
                                icon: me?.is_archived ? Unarchive03Icon : Archive02Icon,
                                onSelect: () => archive.mutate({ chatId: chat.id, value: !me?.is_archived }),
                            },
                        ]
                        : []),
                ],
            },
            {
                id: "danger",
                items: [
                    { id: "delete", label: "Delete conversation", icon: Delete02Icon, variant: "destructive", onSelect: onDelete },
                ],
            },
        ]);
    }, [chat, folder, onDelete, pin, archive, markUnread, mute, unmute]);
}

export function ChatContextMenu(props: ContextMenuProps) {
    const [confirmDelete, setConfirmDelete] = useState(false);
    const sections = useChatListActions(props.chat, props.folder ?? "inbox", () => setConfirmDelete(true));
    const remove = useDeleteChatMutation();

    return (
        <>
            <ContextMenu>
                <ContextMenuTrigger className={props.className ?? "block w-full"}>
                    {props.trigger ?? props.children}
                </ContextMenuTrigger>
                <ContextMenuContent className="bg-background min-w-52">
                    <ContextMenuActions sections={sections} />
                </ContextMenuContent>
            </ContextMenu>

            <AlertDialog open={confirmDelete} onOpenChange={setConfirmDelete}>
                <AlertDialogContent>
                    <AlertDialogHeader>
                        <AlertDialogTitle>Delete this conversation?</AlertDialogTitle>
                        <AlertDialogDescription>
                            The conversation and its history are removed for you only. If someone sends a new
                            message, the chat comes back without the old messages.
                        </AlertDialogDescription>
                    </AlertDialogHeader>
                    <AlertDialogFooter>
                        <AlertDialogCancel>Cancel</AlertDialogCancel>
                        <AlertDialogAction
                            variant="destructive"
                            disabled={remove.isPending}
                            onClick={() => remove.mutate(props.chat.id, { onSuccess: () => setConfirmDelete(false) })}
                        >
                            Delete
                        </AlertDialogAction>
                    </AlertDialogFooter>
                </AlertDialogContent>
            </AlertDialog>
        </>
    )
}
