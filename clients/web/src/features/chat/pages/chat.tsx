import { useParams } from 'react-router-dom';
import React, { useState } from 'react';
import { useChat } from '../hooks/chat.hooks';
import { useSession } from '@/features/auth/hooks';
import SendMessage from '../components/send-message';
import ChatIntro from '../components/chat-intro';
import ChatMessageList from '../components/chat-message-list';
import { useQueryClient } from '@tanstack/react-query';
import { socket, ClientEvent } from '@/realtime';
import { applySeen } from '@/realtime/handlers/chat-cache';
import { useDMOutlet } from '../context/use-chat-outlet';
import { useTypingIndicator } from '../hooks/use-typing-indicator';
import { Marker, MarkerContent, } from "design/components/ui/marker";
import { Button } from 'design/components/ui/button';
import { useChatContext } from '../context/use-chat-context';
import { Cancel01Icon } from '@hugeicons/core-free-icons';
import { HugeiconsIcon } from '@hugeicons/react';
import type { MessageSendDTO } from '../http/chat.http';
import TypingBubble from '../components/type-indicator';
import { Skeleton } from 'design/components/ui/skeleton';

const TypingIndicator = ({ label }: { label: string }) => {
    return (
        <div className="flex gap-.5 items-center max-w-fit">
            <Marker role="status" className="flex items-center gap-2 px-2">
                <MarkerContent className="shimmer">
                    <span className="text-xs text-muted-foreground">{label}</span>
                </MarkerContent>
            </Marker>
            <TypingBubble
                className="shimmer"
                color={["#8E8E93"]}
                size={4}
                dotCount={3}
                gap={0.6}
                bounceHeight={0.8}
                speed={1200}
                animateIn={true}
            />
        </div>
    );
};

const ChatLoadingSkeleton = () => {
    return (
        <div className="flex items-center justify-center h-full">
            <div className="w-full max-w-2xl">
                <Skeleton className="h-4 w-50" />
                <Skeleton className="h-4 w-25 mt-2" />
            </div>
        </div>
    );
};


const Chat = () => {
    const { id } = useParams();
    const { chat, isLoading: isChatLoading } = useDMOutlet();
    const { replying, setReplying } = useChatContext();
    const { messagesData, messageSend, acceptPendingChat, declinePendingChat } = useChat(id as string);
    const [newMessage, setNewMessage] = useState<string>("");
    const { data: session } = useSession();
    const currentUserId = session?.data.user?.id;
    const chatData = chat

    const participants = chatData?.participants.filter((p) => p.user.id !== currentUserId) ?? [];
    const userChat = chatData?.participants.find((p) => p.user.id === currentUserId);
    const isGroup = chatData?.type === "GROUP";

    const queryClient = useQueryClient();
    const messages = messagesData.data?.data?.data;
    const latestMessageId = messages?.[0]?.id ?? null; // list is newest first
    const seenSentFor = React.useRef<string | null>(null);

    // SENT: "chat:seen" exactly once per DM visit, as soon as its messages are loaded.
    // The ref survives StrictMode's double effect run and re-renders, and resets
    // naturally when the user switches to another chat (different id).
    React.useEffect(() => {
        if (!id || messages === undefined) return;
        if (seenSentFor.current === id) return;
        seenSentFor.current = id;

        socket.send(ClientEvent.ChatSeen, { chat_id: id, message_id: latestMessageId });
        // Update our own cache right away (unread dot in the inbox, has_user_seen)
        // so we don't wait for, or refetch from, the server.
        if (currentUserId) {
            applySeen(queryClient, {
                chat_id: id,
                user_id: currentUserId,
                message_id: latestMessageId,
                seen_at: new Date().toISOString(),
            }, currentUserId);
        }
    }, [id, messages, latestMessageId, currentUserId, queryClient]);

    const {
        handleKeystroke,
        stopTyping,
        isAnyoneTyping,
        typingLabel,
    } = useTypingIndicator(id, currentUserId);

    const sendMessage = () => {
        const data: MessageSendDTO = {
            reply_to: replying?.id ?? null,
            content: newMessage
        }
        messageSend.mutate(data);
        setNewMessage("");
        stopTyping();
        setReplying(null)
        // SENT: REST above saves it; this socket copy is only printed by the backend for now.
        socket.send(ClientEvent.ChatMessage, { chat_id: id as string, data })
    }

    if (isChatLoading) {
        return (
            <div className="flex items-center p-8">
                <ChatLoadingSkeleton />
            </div>
        );
    }

    if (replying) {
        document.getElementById("message-send-input").focus({ preventScroll: true });
    }

    return (
        <div className="flex flex-col gap-3 h-full justify-between min-h-0 max-h-[calc(100vh-4.5rem)] p-2">
            {/* <pre>{JSON.stringify(userChat, null, 2)}</pre> */}
            {/* <div className='border p-10 border-amber-400 h-full'> */}
            <ChatMessageList
                messages={messages ?? []}
                isLoading={messagesData.isLoading}
                currentUserId={currentUserId}
                header={<ChatIntro participants={participants} isGroup={isGroup} />}
            />
            {/* </div> */}
            {/* </div> */}
            {isAnyoneTyping && (
                <div className='animate-[slideInUp_0.3s_ease-out]'>
                    <TypingIndicator label={typingLabel} />
                </div>
            )}
            {replying && (
                <div className="flex items-center justify-between border-t pt-4 px-4">
                    <div className="min-w-0">
                        <p className="text-sm text-muted-foreground">
                            Replying to <span className='font-medium text-foreground'>@{replying.sender.username}</span>
                        </p>

                        <p className="truncate text-xs text-muted-foreground">
                            {replying.content}
                        </p>
                    </div>

                    <Button
                        variant="ghost"
                        size="icon"
                        onClick={() => setReplying(null)}
                    >
                        <HugeiconsIcon icon={Cancel01Icon} />
                    </Button>
                </div>
            )}
            {userChat?.status === "accepted" ? (
                <SendMessage
                    message={newMessage}
                    setMessage={setNewMessage}
                    sendMessage={() => sendMessage()}
                    onKeystroke={handleKeystroke}
                />
            ) : (
                <div className="flex justify-center gap-2">
                    <Button
                        onClick={() => acceptPendingChat.mutate(id as string)}
                        disabled={acceptPendingChat.isPending}
                        size='lg'
                        variant='glass'
                    >
                        Accept
                    </Button>
                    <Button
                        onClick={() => declinePendingChat.mutate(id as string)}
                        disabled={declinePendingChat.isPending}
                        variant="destructive"
                        size='lg'
                    >
                        Decline
                    </Button>
                </div>
            )}
        </div>
    );
};

export default Chat;