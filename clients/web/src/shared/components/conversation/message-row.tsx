import type { ReactNode } from "react";
import { Bubble, BubbleContent } from "design/components/ui/bubble";
import { HugeiconsIcon } from "@hugeicons/react";
import { Alert02Icon, LockIcon, Pin02Icon } from "@hugeicons/core-free-icons";
import { cn } from "design/lib/utils";
import Linkify from "linkify-react";
import { MessageContextMenu } from "./message-context-menu";
import { MessageHoverActions } from "./message-hover-actions";
import { MessageMediaGrid } from "./media-grid";
import { ReactionChips } from "./reaction-chips";
import type { ConversationMessage, MessageActionsModel } from "./types";

export type MessageRowProps<M extends ConversationMessage> = {
    message: M;
    isOwn: boolean;
    myId?: string;
    actions: MessageActionsModel;
    /** shown instead of the bubble while editing (e.g. <InlineEditor />) */
    editor?: ReactNode;
    /**
     * The readable text. Defaults to `content`; return null for an encrypted
     * message that can't be decrypted (shows "Encrypted message").
     */
    getText?: (message: M) => string | null;
    /** extra content under the bubble (thread replies count, link preview...) */
    footer?: ReactNode;
    className?: string;
};

const defaultText = (m: ConversationMessage) => (m.is_encrypted ? null : m.content || null);

const scrollToMessage = (id: string) =>
    document.getElementById(`chat-message-${id}`)?.scrollIntoView({ behavior: "smooth", block: "center" });

/**
 * One message line: long-press/right-click menu over the whole line, reply
 * preview, media, bubble (or editor), reaction chips, meta and the desktop
 * hover toolbar. Feature-agnostic: the feature passes the actions.
 */
export function MessageRow<M extends ConversationMessage>({
    message,
    isOwn,
    myId,
    actions,
    editor,
    getText = defaultText,
    footer,
    className,
}: MessageRowProps<M>) {
    const text = getText(message);
    const isEditing = !!editor;

    return (
        <MessageContextMenu actions={actions}>
            <div
                id={`chat-message-${message.id}`}
                className={cn(
                    "group/message-row relative flex w-full items-center gap-1.5",
                    isOwn ? "flex-row-reverse" : "flex-row",
                    className,
                )}
            >
                <div className={cn("flex min-w-0 max-w-[min(36rem,85%)] flex-col gap-1", isOwn ? "items-end" : "items-start")}>
                    {message.reply_to && !message.is_deleted && (
                        <button
                            type="button"
                            onClick={() => scrollToMessage(message.reply_to!.id)}
                            className={cn(
                                "max-w-full rounded-md border-l-2 border-primary/50 bg-accent/50 px-2 py-1 text-xs text-muted-foreground text-left hover:bg-accent transition-colors cursor-pointer",
                                isOwn ? "self-end" : "self-start"
                            )}
                        >
                            <p className="line-clamp-2 wrap-break-words">
                                {message.reply_to.content}
                            </p>
                        </button>
                    )}

                    {message.is_deleted ? (
                        <div className="rounded-xl border border-dashed px-3 py-2 text-sm italic text-muted-foreground">
                            This message was deleted
                        </div>
                    ) : (
                        <>
                            <MessageMediaGrid media={message.media} align={isOwn ? "end" : "start"} />
                            {isEditing ? editor : (text || message.is_encrypted) && (
                                <Bubble
                                    variant={isOwn ? "tinted" : "outline"}
                                    // the design Bubble caps itself at 80% of its parent; this
                                    // column is already capped, so let the bubble use all of it
                                    className={cn("relative max-w-full", message._local === "sending" && "opacity-70")}
                                >
                                    <BubbleContent>
                                        {text ? (
                                            <Linkify
                                                options={{
                                                    className: "text-blue-600 hover:text-blue-700 underline",
                                                    target: "_blank",
                                                    rel: "noopener noreferrer",
                                                }}
                                            >
                                                {text}
                                            </Linkify>
                                        ) : (
                                            <span className="inline-flex items-center gap-1 italic text-muted-foreground">
                                                <HugeiconsIcon icon={LockIcon} className="size-3.5" /> Encrypted message
                                            </span>
                                        )}
                                    </BubbleContent>
                                </Bubble>
                            )}
                        </>
                    )}

                    <ReactionChips
                        reactions={message.reactions}
                        myId={myId}
                        onReact={actions.onReact}
                        align={isOwn ? "end" : "start"}
                    />

                    {(message.edited_at || message.is_pinned) && !message.is_deleted && (
                        <span className="flex items-center gap-1 text-[11px] text-muted-foreground px-1">
                            {message.is_pinned && <HugeiconsIcon icon={Pin02Icon} className="size-3" />}
                            {message.is_pinned && "Pinned"}
                            {message.is_pinned && message.edited_at && " · "}
                            {message.edited_at && "Edited"}
                        </span>
                    )}

                    {message._local === "failed" && (
                        <span className="flex items-center gap-1.5 text-xs text-destructive px-1">
                            <HugeiconsIcon icon={Alert02Icon} className="size-3.5" />
                            Not sent.
                            {actions.retry && (
                                <button type="button" className="font-medium underline cursor-pointer" onClick={actions.retry}>
                                    Retry
                                </button>
                            )}
                            {actions.discard && (
                                <button type="button" className="text-muted-foreground underline cursor-pointer" onClick={actions.discard}>
                                    Discard
                                </button>
                            )}
                        </span>
                    )}

                    {footer}
                </div>
                <MessageHoverActions actions={actions} isOwn={isOwn} hidden={isEditing || message._local === "sending"} />
            </div>
        </MessageContextMenu>
    );
}
