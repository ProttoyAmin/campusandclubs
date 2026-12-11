import { InlineEditor, MessageRow as ConversationMessageRow } from "@/shared/components/conversation";
import { toast } from "design/components/ui/toast";
import type { Message as MessageT } from "../../http/chat.http";
import { useChatContext } from "../../context/use-chat-context";
import { useEditMessageMutation } from "../../mutations";
import { useMessageActions } from "./use-message-actions";

/**
 * A DM message line: the shared MessageRow wired to chat's actions, inline
 * edit and context. Club zones / event chats write the same small wrapper
 * around their own actions.
 */
export function MessageRow({ message, isOwn }: { message: MessageT; isOwn: boolean }) {
    const actions = useMessageActions(message);
    const { me, chatId, editingId, setEditingId } = useChatContext();
    const edit = useEditMessageMutation(chatId);
    const isEditing = editingId === message.id && !message.is_deleted && !message._local;

    return (
        <ConversationMessageRow
            message={message}
            isOwn={isOwn}
            myId={me?.id}
            actions={actions}
            editor={
                isEditing ? (
                    <InlineEditor
                        initialValue={message.content}
                        isPending={edit.isPending}
                        onCancel={() => setEditingId(null)}
                        onSave={(content) =>
                            edit.mutate(
                                { messageId: message.id, content },
                                {
                                    onSuccess: () => setEditingId(null),
                                    onError: (e) => toast.add({ title: "Couldn't edit", description: e?.message ?? "Try again." }),
                                },
                            )
                        }
                    />
                ) : undefined
            }
        />
    );
}

export { MessageRow as ChatMessageRow };
