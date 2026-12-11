import { useNavigate, useParams } from 'react-router-dom';
import React, { useState } from 'react';
import { useChatMessages } from '../queries';
import { useAcceptChatRequestMutation, useDeclineChatRequestMutation, useSendMessage } from '../mutations';
import { paths } from '@/settings/routes';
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
    const chatId = id as string;
    const navigate = useNavigate();
    const { chat, isLoading: isChatLoading } = useDMOutlet();
    const { replying, setReplying, me } = useChatContext();
    const messagesQuery = useChatMessages(chatId);
    const { send } = useSendMessage(chatId, me);
    const acceptPendingChat = useAcceptChatRequestMutation();
    const declinePendingChat = useDeclineChatRequestMutation();
    const [newMessage, setNewMessage] = useState<string>("");
    const currentUserId = me?.id;
    const chatData = chat

    const participants = chatData?.participants.filter((p) => p.user.id !== currentUserId) ?? [];
    const userChat = chatData?.participants.find((p) => p.user.id === currentUserId);
    const isGroup = chatData?.type === "GROUP";
    const myStatus = chatData?.me?.status ?? userChat?.status;

    const queryClient = useQueryClient();
    const messages = messagesQuery.messages; // newest first
    const isLoaded = messagesQuery.isSuccess;

    // Newest message from someone else (the one "seen" points at).
    const latestIncoming = messages.find((m) => !m._local && m.sender?.id !== currentUserId);
    const seenSentFor = React.useRef<string | null>(null);

    // SENT: "chat:seen"
    //  - once when the user opens the DM (as soon as messages are loaded), and
    //  - again only when a new message from someone else arrives while the
    //    chat is open and the tab is visible.
    // The server marks everything up to that message seen (a watermark).
    React.useEffect(() => {
        if (!chatId || !isLoaded) return;
        const key = `${chatId}:${latestIncoming?.id ?? "none"}`;
        if (seenSentFor.current === key) return;
        const firstVisit = !seenSentFor.current?.startsWith(`${chatId}:`);
        if (!firstVisit && (!latestIncoming || latestIncoming.has_user_seen)) {
            seenSentFor.current = key;
            return;
        }

        const markSeen = () => {
            seenSentFor.current = key;
            const messageId = latestIncoming?.id ?? null;
            socket.send(ClientEvent.ChatSeen, { chat_id: chatId, message_id: messageId });
            // Update our own cache right away (unread dot, has_user_seen).
            if (currentUserId) {
                applySeen(queryClient, {
                    chat_id: chatId,
                    user_id: currentUserId,
                    message_id: messageId,
                    seen_at: new Date().toISOString(),
                }, currentUserId);
            }
        };

        if (typeof document === "undefined" || !document.hidden) {
            markSeen();
            return;
        }
        const onVisible = () => {
            if (!document.hidden) markSeen();
        };
        document.addEventListener("visibilitychange", onVisible);
        return () => document.removeEventListener("visibilitychange", onVisible);
    }, [chatId, isLoaded, latestIncoming, currentUserId, queryClient]);

    const {
        handleKeystroke,
        stopTyping,
        isAnyoneTyping,
        typingLabel,
    } = useTypingIndicator(id, currentUserId);

    const sendMessage = (files: File[] = []) => {
        if (!newMessage.trim() && files.length === 0) return;
        const data: MessageSendDTO = {
            reply_to: replying?.id ?? null,
            content: newMessage,
            files,
        }
        // REST saves it (idempotent by client_msg_id); the message shows right
        // away as "sending" and can be retried if it fails.
        send(data, replying ? { id: replying.id, sender: replying.sender, content: replying.content } : null);
        setNewMessage("");
        stopTyping();
        setReplying(null)
    }

    if (isChatLoading) {
        return (
            <div className="flex items-center p-8">
                <ChatLoadingSkeleton />
            </div>
        );
    }

    if (replying) {
        document.getElementById("message-send-input")?.focus({ preventScroll: true });
    }

    return (
        <div className="flex flex-col gap-3 h-full justify-between min-h-0 max-h-[calc(100vh-4.5rem)] p-2">
            {/* <pre>{JSON.stringify(userChat, null, 2)}</pre> */}
            {/* <div className='border p-10 border-amber-400 h-full'> */}
            <ChatMessageList
                messages={messages}
                isLoading={messagesQuery.isLoading}
                currentUserId={currentUserId}
                chat={chatData}
                hasMore={messagesQuery.hasNextPage}
                isLoadingMore={messagesQuery.isFetchingNextPage}
                onLoadMore={() => messagesQuery.fetchNextPage()}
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
            {myStatus === "accepted" ? (
                <SendMessage
                    message={newMessage}
                    setMessage={setNewMessage}
                    sendMessage={sendMessage}
                    onKeystroke={handleKeystroke}
                />
            ) : myStatus && myStatus !== "pending" ? (
                <p className="text-center text-sm text-muted-foreground py-3">
                    You can't reply to this conversation.
                </p>
            ) : (
                <div className="flex justify-center gap-2">
                    <Button
                        onClick={() => acceptPendingChat.mutate(chatId, {
                            onSuccess: () => navigate(paths.private.chat.inbox(chatId), { replace: true }),
                        })}
                        disabled={acceptPendingChat.isPending}
                        size='lg'
                        variant='glass'
                    >
                        Accept
                    </Button>
                    <Button
                        onClick={() => declinePendingChat.mutate(chatId, {
                            onSuccess: () => navigate(paths.private.chat.requests, { replace: true }),
                        })}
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