import type { ReactNode } from "react";
import { Skeleton } from "design/components/ui/skeleton";
import { MessageTimeline, timeAgo } from "@/shared/components/conversation";
import type { ChatResponse, Message as MessageT } from "../http/chat.http";
import { MessageRow } from "./message/message-row";

interface ChatMessageListProps {
    /** newest first */
    messages: MessageT[];
    isLoading: boolean;
    currentUserId?: string;
    chat?: ChatResponse;
    header?: ReactNode;
    className?: string;
    hasMore?: boolean;
    isLoadingMore?: boolean;
    onLoadMore?: () => void;
}

const MessageListLoadingSkeleton = () => {
    return (
        <div className="flex flex-col h-full pl-14 gap-4">
            <div className="w-full max-w-4xl">
                <Skeleton className="h-4 w-80" />
                <Skeleton className="h-4 w-50 mt-2" />
            </div>
            <div className="w-full place-items-end">
                <Skeleton className="h-4 w-80" />
                <Skeleton className="h-4 w-50 mt-2" />
            </div>
            <div className="w-full max-w-4xl">
                <Skeleton className="h-4 w-80" />
                <Skeleton className="h-4 w-50 mt-2" />
            </div>
            <div className="w-full place-items-end">
                <Skeleton className="h-4 w-80" />
                <Skeleton className="h-4 w-50 mt-2" />
            </div>
        </div>
    )
}

/** "Seen" / "Seen by N" / "Sent · 5 minutes ago" under my latest message (DM-specific). */
function LastMessageStatus({ message, currentUserId, chat }: { message?: MessageT; currentUserId?: string; chat?: ChatResponse }) {
    if (!message || message._local) return null;
    const mine = message.sender?.id === currentUserId;

    if (!mine) {
        return (
            <div className="text-left ml-12">
                <span className="font-normal text-xs text-muted-foreground">{timeAgo(message.created_at)}</span>
            </div>
        );
    }

    const seen = (message.statuses ?? []).filter((s) => s.user?.id !== currentUserId && s.status === "seen");
    let label = `Sent · ${timeAgo(message.created_at)}`;
    if (seen.length > 0) {
        label = chat?.type === "DIRECT" || (chat?.participants?.length ?? 0) <= 2
            ? `Seen · ${timeAgo(seen[0].seen_at ?? message.created_at)}`
            : `Seen by ${seen.length}`;
    }
    return (
        <div className="text-right mr-4">
            <span className="font-normal text-xs text-muted-foreground">{label}</span>
        </div>
    );
}

/** DM timeline: the shared MessageTimeline + chat rows + read status. */
const ChatMessageList = ({
    messages,
    isLoading,
    currentUserId,
    chat,
    header,
    className,
    hasMore,
    isLoadingMore,
    onLoadMore,
}: ChatMessageListProps) => {
    if (isLoading) {
        return <MessageListLoadingSkeleton />;
    }

    return (
        <MessageTimeline
            messages={messages}
            myId={currentUserId}
            renderMessage={(m, isOwn) => <MessageRow message={m} isOwn={isOwn} />}
            footer={<LastMessageStatus message={messages[0]} currentUserId={currentUserId} chat={chat} />}
            header={header}
            hasMore={hasMore}
            isLoadingMore={isLoadingMore}
            onLoadMore={onLoadMore}
            className={className}
        />
    );
};

export default ChatMessageList;
