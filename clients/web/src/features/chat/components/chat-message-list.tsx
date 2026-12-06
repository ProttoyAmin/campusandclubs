import ChatMessageBubble from "./chat-message-bubble";
import type { Message as MessageT } from "../http/chat.http";
import type { ReactNode } from "react";
import { getTimeAgo } from "@/utils/format-date";
import { Skeleton } from "design/components/ui/skeleton";

interface ChatMessageListProps {
    messages: MessageT[];
    isLoading: boolean;
    currentUserId?: string;
    header?: ReactNode;
    className?: string;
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


const groupBySender = (messages: MessageT[]): MessageT[][] => {
    const groups: MessageT[][] = [];
    for (const message of messages) {
        const lastGroup = groups[groups.length - 1];
        if (lastGroup && lastGroup[0].sender.id === message.sender.id) {
            lastGroup.push(message);
        } else {
            groups.push([message]);
        }
    }
    return groups;
};

const ChatMessageList = ({ messages, isLoading, currentUserId, header, className }: ChatMessageListProps) => {
    // Container is flex-col-reverse, so the DOM's first child renders at the
    // bottom of the screen. Reversing the array puts the newest message
    // first in the DOM → bottom of screen, oldest last → top, right under `header`.
    // Assumes `messages` comes oldest-first from the API — flip this reverse if not.
    const groups = groupBySender(messages);
    const lastMessage = messages[0];

    if (isLoading) {
        return <MessageListLoadingSkeleton />;
    }



    return (
        <div className={`flex-1 min-h-0 overflow-y-auto flex flex-col-reverse scrollbar-none ${className}`}>
            <div className={`${lastMessage?.sender?.id === currentUserId ? "text-right mr-4" : "text-left ml-12"}`}>
                <span className="font-normal text-xs text-muted-foreground">{getTimeAgo(lastMessage?.created_at)} ago</span>
            </div>
            {groups.map((group) => (
                <ChatMessageBubble key={group[0].id} messages={group} isOwn={group[0].sender.id === currentUserId} />
            ))}
            {header}
        </div>
    );
};

export default ChatMessageList;