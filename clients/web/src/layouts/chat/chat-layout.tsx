import { Outlet, useParams } from "react-router-dom";
import { useChatDetail } from "@/features/chat/queries";
import ChatLayoutHeader from "@/features/chat/components/layout/layout-header";
import { ChatProvider } from "@/features/chat/context/use-chat-context";
import { MessageDialogs } from "@/features/chat/components/message/message-dialogs";
import { useChatMe } from "@/features/chat/hooks/use-chat-me";
import { usePageHeader } from "@/shared/hooks/use-page-header";
import React from "react";

const ChatLayout = () => {
    const { id } = useParams();
    const chatDetail = useChatDetail(id);
    const me = useChatMe();
    const chat = chatDetail.data?.data;
    const pageHeader = usePageHeader();

    return (
        // key: a fresh provider (reply draft, open dialog) per conversation
        <ChatProvider key={id} chatId={id!} chat={chat} me={me}>
            <div className="flex flex-col h-full w-full overflow-hidden">
                <div className="px-4 py-2 shrink-0 sticky top-0 bg-background/80 backdrop-blur z-10">
                    {pageHeader.actions ?? (
                        <ChatLayoutHeader
                            chat={chat}
                            currentUserId={me?.id}
                            isLoading={chatDetail.isLoading}
                        />
                    )}
                </div>
                <div className="flex-1 overflow-hidden min-h-0">
                    <Outlet
                        context={{
                            chat,
                            chatError: chatDetail.error,
                            isLoading: chatDetail.isLoading,
                        }}
                    />
                </div>
            </div>
            <MessageDialogs />
        </ChatProvider>
    );
};

export default ChatLayout;
