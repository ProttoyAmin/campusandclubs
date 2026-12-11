import { Fragment, type ReactNode } from "react";
import { Button } from "design/components/ui/button";
import { Spinner } from "design/components/ui/spinner";
import { cn } from "design/lib/utils";
import { MessageGroup } from "./message-group";
import type { ConversationMessage } from "./types";
import { formatSeparator, startsNewBlock } from "./utils";

type TimelineItem<M> =
    | { type: "separator"; key: string; at: string }
    | { type: "group"; key: string; messages: M[] }; // oldest first

const keyOf = (m: ConversationMessage) => m.client_msg_id ?? m.id;

/**
 * Oldest-first timeline: a separator starts each block (first message, a gap
 * of TIMELINE_GAP_MS or a new day), and a block holds sender groups.
 */
export function buildTimeline<M extends ConversationMessage>(newestFirst: M[]): TimelineItem<M>[] {
    const items: TimelineItem<M>[] = [];
    let prev: M | undefined;
    for (const m of [...newestFirst].reverse()) {
        const last = items[items.length - 1];
        if (startsNewBlock(prev, m)) {
            items.push({ type: "separator", key: `sep-${m.id}`, at: m.created_at });
            items.push({ type: "group", key: `grp-${keyOf(m)}`, messages: [m] });
        } else if (last?.type === "group" && last.messages[0].sender?.id === m.sender?.id) {
            last.messages.push(m);
        } else {
            items.push({ type: "group", key: `grp-${keyOf(m)}`, messages: [m] });
        }
        prev = m;
    }
    return items;
}

export type MessageTimelineProps<M extends ConversationMessage> = {
    /** newest first (as most APIs page them) */
    messages: M[];
    myId?: string;
    /** render one message line, usually a feature wrapper around <MessageRow /> */
    renderMessage: (message: M, isOwn: boolean) => ReactNode;
    /** at the very bottom, under the newest message (status, "seen", typing...) */
    footer?: ReactNode;
    /** at the top once there's nothing older to load (intro, channel header...) */
    header?: ReactNode;
    hasMore?: boolean;
    isLoadingMore?: boolean;
    onLoadMore?: () => void;
    loadMoreLabel?: string;
    className?: string;
};

/**
 * A scrollable message timeline with timestamp separators, sender groups and
 * a "load previous" button. It's flex-col-reverse, so it opens scrolled to
 * the newest message and keeps position when older pages load.
 */
export function MessageTimeline<M extends ConversationMessage>({
    messages,
    myId,
    renderMessage,
    footer,
    header,
    hasMore,
    isLoadingMore,
    onLoadMore,
    loadMoreLabel = "Load previous messages",
    className,
}: MessageTimelineProps<M>) {
    // flex-col-reverse: the first DOM child sits at the bottom, so render newest first.
    const timeline = buildTimeline(messages).reverse();

    return (
        <div className={cn("flex-1 min-h-0 overflow-y-auto flex flex-col-reverse gap-1 scrollbar-none", className)}>
            {footer}
            {timeline.map((item) => {
                if (item.type === "separator") {
                    return (
                        <div key={item.key} className="flex items-center justify-center py-3">
                            <span className="text-[11px] font-medium text-muted-foreground">
                                {formatSeparator(item.at)}
                            </span>
                        </div>
                    );
                }
                const sender = item.messages[0].sender;
                const isOwn = !!myId && sender?.id === myId;
                return (
                    <MessageGroup key={item.key} sender={sender} isOwn={isOwn}>
                        {item.messages.map((m) => (
                            <Fragment key={keyOf(m)}>{renderMessage(m, isOwn)}</Fragment>
                        ))}
                    </MessageGroup>
                );
            })}
            {hasMore ? (
                <div className="flex justify-center py-3">
                    <Button variant="outline" size="sm" className="rounded-full" onClick={onLoadMore} disabled={isLoadingMore}>
                        {isLoadingMore ? <Spinner className="size-4" /> : loadMoreLabel}
                    </Button>
                </div>
            ) : (
                header
            )}
        </div>
    );
}
