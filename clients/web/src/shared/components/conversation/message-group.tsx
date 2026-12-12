import type { ReactNode } from "react";
import { Avatar, AvatarFallback, AvatarImage } from "design/components/ui/avatar";
import { BubbleGroup } from "design/components/ui/bubble";
import { Message, MessageAvatar, MessageContent, MessageHeader } from "design/components/ui/message";
import type { ConversationUser } from "./types";
import { userInitial, userLabel } from "@/utils/unavailable-user";

/**
 * Consecutive messages from one sender: avatar + name (for others) and the
 * rows. Pass the rows as children (usually <MessageRow /> per message).
 */
export function MessageGroup({
    sender,
    isOwn,
    children,
    showSender = true,
}: {
    sender: ConversationUser;
    isOwn: boolean;
    children: ReactNode;
    /** e.g. false in a 1:1 chat if you want to hide the name */
    showSender?: boolean;
}) {
    return (
        <div>
            <Message align={isOwn ? "end" : "start"}>
                {!isOwn && (
                    <MessageAvatar>
                        <Avatar>
                            <AvatarImage src={sender?.avatar ?? undefined} alt={userLabel(sender)} />
                            <AvatarFallback>{userInitial(sender)}</AvatarFallback>
                        </Avatar>
                    </MessageAvatar>
                )}
                <MessageContent className="w-full">
                    {/* w-full: MessageContent self-aligns its children to the end for own
                        messages, which would shrink the group to its content and squeeze bubbles */}
                    <BubbleGroup className="w-full">
                        {!isOwn && showSender && <MessageHeader>{userLabel(sender)}</MessageHeader>}
                        {children}
                    </BubbleGroup>
                </MessageContent>
            </Message>
        </div>
    );
}
