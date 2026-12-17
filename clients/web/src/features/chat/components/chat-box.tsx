import {
    Avatar,
    AvatarFallback,
    AvatarImage,
    AvatarGroup,
    AvatarGroupCount,
} from "design/components/ui/avatar";
import { type ChatResponse, type Message } from "../http/chat.http";
import { getTimeAgo } from "@/utils/format-date";
import { HugeiconsIcon } from "@hugeicons/react";
import { BellOffIcon, Pin02Icon } from "@hugeicons/core-free-icons";
import { useTypingIndicator } from "../hooks/use-typing-indicator";
import TypingBubble from "./type-indicator";
import { isChatUnread } from "./chat-context-menu";
import { userInitial, userLabel } from "@/utils/unavailable-user";
import AppAvatarGroup from "@/features/user/components/profile/avatar-bubble";
import React from "react";
import { getUsersFromParticipants } from "../utils";
import type { UserMinimal } from "@campus/api";

/** One-line preview of the last message. */
const previewOf = (m: Message | null | undefined) => {
    if (!m) return "";
    if (m.is_deleted) return "Message deleted";
    if (m.is_encrypted) return "Encrypted message";
    if (m.content) return m.content.length > 50 ? `${m.content.slice(0, 50)}...` : m.content;
    if (m.media?.length) return m.media.length > 1 ? `${m.media.length} attachments` : "Sent an attachment";
    return "";
};

const MAX_VISIBLE = 3;

const ChatBox = ({
    chat,
    currentUserId,
    isActive = false,
}: {
    chat: ChatResponse;
    currentUserId?: string;
    isActive?: boolean;
}) => {
    const unread = isChatUnread(chat);
    const participants = chat.participants.filter(
        (p) => p.user.id !== currentUserId,
    );
    const { isAnyoneTyping } = useTypingIndicator(chat.id, currentUserId);
    const members: UserMinimal[] = React.useMemo(
        () => getUsersFromParticipants(participants),
        [chat]
    )

    const getChatLabel = () => {
        if (chat.type === "GROUP") return chat.name as string;
        return userLabel(participants[0]?.user);
    };

    return (
        <div
            className={`relative flex gap-4 py-6 md:px-4 rounded-2xl cursor-pointer hover:border-primary transition-all ease-linear hover:bg-card-foreground/5 ${isActive ? "bg-card-foreground/7" : ""}`}
        >
            <div className="relative rounded-full">
                {/* {chat?.type === "GROUP" ? (
                    <AvatarGroup>
                        {participants.slice(0, MAX_VISIBLE).map((p) => (
                            <Avatar key={p.id} size="xl">
                                <AvatarImage src={p.user.avatar ?? undefined} />
                                <AvatarFallback>
                                    {userInitial(p.user)}
                                </AvatarFallback>
                            </Avatar>
                        ))}
                        {participants.length > MAX_VISIBLE && (
                            <AvatarGroupCount>
                                +{participants.length - MAX_VISIBLE}
                            </AvatarGroupCount>
                        )}
                    </AvatarGroup>
                ) : (
                    <Avatar size="xl">
                        <AvatarImage src={participants[0]?.user.avatar ?? undefined} />
                        <AvatarFallback>
                            {userInitial(participants[0]?.user)}
                        </AvatarFallback>
                    </Avatar>
                )} */}
                <AppAvatarGroup users={members} max={2} size="lg" />
                {isAnyoneTyping && (
                    <TypingBubble
                        className="absolute -right-1 -bottom-1"
                        dotsClassName="bg-gray-700 ring-[1px] ring-gray-700"
                        shimmer
                        motion="bounce"
                        color="#8E8E93"
                        shimmerColor="transparent"
                        size={4}
                    />
                )}
            </div>
            <div className="flex-1">
                <div className="flex items-center justify-between">
                    <p className={`text-base flex items-center gap-1.5 ${unread ? "font-semibold" : ""}`}>
                        {getChatLabel()}
                        {chat.me?.is_muted && <HugeiconsIcon icon={BellOffIcon} className="size-3.5 text-muted-foreground" />}
                        {chat.me?.is_pinned && <HugeiconsIcon icon={Pin02Icon} className="size-3.5 text-muted-foreground" />}
                    </p>
                    <p className="text-xs text-muted-foreground">
                        {chat?.last_message?.created_at ? getTimeAgo(chat.last_message.created_at) : ""}
                    </p>
                </div>
                {/* <h3 className='text-sm font-semibold'>{chat?.id}</h3> */}
                <h3
                    className={`text-sm ${unread ? "font-medium" : "text-muted-foreground"} max-w-50 truncate`}
                >
                    <span className="font-semibold">
                        {chat.last_message?.sender?.id === currentUserId ? "You: " : ""}
                    </span>
                    {previewOf(chat.last_message)}
                </h3>
            </div>
            {unread && (
                (chat.unread_count ?? 0) > 1 ? (
                    <div className="absolute top-3/5 right-3 md:right-6 translate-y-[-50%] min-w-5 h-5 px-1.5 rounded-full bg-blue-600 text-[11px] font-semibold text-white flex items-center justify-center">
                        {(chat.unread_count ?? 0) > 99 ? "99+" : chat.unread_count}
                    </div>
                ) : (
                    <div className="absolute top-3/5 right-3 md:right-6 translate-y-[-50%] bg-blue-600 rounded-full w-2 h-2 flex items-center justify-center"></div>
                )
            )}
        </div>
    );
};

export default ChatBox;
