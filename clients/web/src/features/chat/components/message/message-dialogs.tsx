import { HugeiconsIcon } from "@hugeicons/react";
import { ViewIcon } from "@hugeicons/core-free-icons";
import { Avatar, AvatarFallback, AvatarImage } from "design/components/ui/avatar";
import { Spinner } from "design/components/ui/spinner";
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
import { toast } from "design/components/ui/toast";
import ResponsiveDialog from "@/shared/components/responsive-dialog";
import EmptyState from "@/shared/components/empty-state";
import { useChatContext } from "../../context/use-chat-context";
import { useSeenBy } from "../../queries";
import { useDeleteMessageMutation } from "../../mutations";
import type { Message } from "../../http/chat.http";
import { formatFull } from "../../utils";
import { isUnavailable, userInitial, userLabel } from "@/utils/unavailable-user";

/** Hosts every message dialog once per chat; actions open them via ChatContext. */
export function MessageDialogs() {
    const { dialog, closeDialog } = useChatContext();
    return (
        <>
            <SeenByDialog message={dialog?.type === "seen-by" ? dialog.message : null} onClose={closeDialog} />
            <DeleteMessageDialog
                message={dialog?.type === "delete" ? dialog.message : null}
                forEveryone={dialog?.type === "delete" ? dialog.forEveryone : false}
                onClose={closeDialog}
            />
        </>
    );
}

type DialogProps = { message: Message | null; onClose: () => void };

function SeenByDialog({ message, onClose }: DialogProps) {
    const { data, isLoading } = useSeenBy(message?.id);

    return (
        <ResponsiveDialog
            open={!!message}
            onOpenChange={(open) => !open && onClose()}
            title="Seen by"
            description={message ? `Sent ${formatFull(message.created_at)}` : undefined}
            guardDirty={false}
        >
            {isLoading ? (
                <div className="flex justify-center p-6"><Spinner /></div>
            ) : data?.length ? (
                <ul className="flex flex-col gap-3 py-2">
                    {data.map((entry, i) => (
                        <li key={entry.user.id ?? `unavailable-${i}`} className="flex items-center gap-3">
                            <Avatar>
                                <AvatarImage src={entry.user.avatar ?? undefined} alt={userLabel(entry.user)} />
                                <AvatarFallback>{userInitial(entry.user)}</AvatarFallback>
                            </Avatar>
                            <div className="flex-1 min-w-0">
                                <p className="text-sm font-medium truncate">{isUnavailable(entry.user) ? userLabel(entry.user) : `@${entry.user.username}`}</p>
                                <p className="text-xs text-muted-foreground">{formatFull(entry.seen_at)}</p>
                            </div>
                        </li>
                    ))}
                </ul>
            ) : (
                <EmptyState
                    icon={<HugeiconsIcon icon={ViewIcon} className="size-6" />}
                    title="Not seen yet"
                    description="No one has seen this message yet, or they have read receipts turned off."
                />
            )}
        </ResponsiveDialog>
    );
}

function DeleteMessageDialog({ message, forEveryone, onClose }: DialogProps & { forEveryone: boolean }) {
    const { chatId } = useChatContext();
    const del = useDeleteMessageMutation(chatId);

    const confirm = () => {
        if (!message) return;
        del.mutate(
            { messageId: message.id, forEveryone },
            {
                onSuccess: onClose,
                onError: (e) => toast.add({ title: "Couldn't delete", description: e?.message ?? "Try again." }),
            },
        );
    };

    return (
        <AlertDialog open={!!message} onOpenChange={(open) => !open && onClose()}>
            <AlertDialogContent>
                <AlertDialogHeader>
                    <AlertDialogTitle>{forEveryone ? "Delete for everyone?" : "Delete for you?"}</AlertDialogTitle>
                    <AlertDialogDescription>
                        {forEveryone
                            ? "This message will be removed for everyone in the chat. They'll see that a message was deleted."
                            : "This message will be removed from your view only. Others can still see it."}
                    </AlertDialogDescription>
                </AlertDialogHeader>
                <AlertDialogFooter>
                    <AlertDialogCancel>Cancel</AlertDialogCancel>
                    <AlertDialogAction variant="destructive" onClick={confirm} disabled={del.isPending}>
                        Delete
                    </AlertDialogAction>
                </AlertDialogFooter>
            </AlertDialogContent>
        </AlertDialog>
    );
}
