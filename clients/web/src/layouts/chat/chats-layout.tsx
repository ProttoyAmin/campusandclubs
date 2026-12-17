import { useSectionId } from '@/shared/hooks/id';
import { Outlet, useLocation, useMatch, Navigate } from 'react-router-dom';
import { paths, routes } from '@/settings/routes';
import { CHAT_RESERVED_SEGMENTS } from '@/settings/routes/chat.routes';
import { useChatList } from '@/features/chat/queries';
import Chats from '@/features/chat/pages/chats';
import ChatFolderList from '@/features/chat/pages/chat-requests';
import type { ChatFolder } from '@/features/chat/http/chat.http';
import type { UserMinimal } from '@campus/api';
import { Spinner } from 'design/components/ui/spinner';
import BottomBar from '@/components/bottom-bar';

const isChatId = (id: string | undefined): id is string =>
    !!id && !(CHAT_RESERVED_SEGMENTS as readonly string[]).includes(id);

/**
 * /chats/* shell.
 *
 *  left column   the list for the current folder:
 *                  /chats/requests[/:id]  -> message requests
 *                  /chats/archived[/:id]  -> archived chats
 *                  anything else          -> inbox
 *  right column  the outlet (conversation, new chat or the empty placeholder)
 *
 * On mobile only one column shows: the conversation when one is open,
 * otherwise the list (so /chats/requests is the full requests page).
 */
const ChatsLayout = () => {
    const location = useLocation();
    const sectionId = useSectionId("section-layout", 20);

    const inboxMatch = useMatch(routes.chat.inbox);
    // Pages inside a conversation (info, media, members, ...): /chats/:id/<anything>.
    const innerMatch = useMatch(`${routes.chat.inbox}/*`);
    const requestMatch = useMatch(routes.chat.requestInbox);
    const archivedMatch = useMatch(routes.chat.archivedInbox);

    const folder: ChatFolder = location.pathname.startsWith(routes.chat.requests)
        ? "requests"
        : location.pathname.startsWith(routes.chat.archived)
            ? "archived"
            : "inbox";

    // "/chats/:id" also matches "/chats/requests", so ignore reserved segments.
    const activeChatId =
        requestMatch?.params.id ??
        archivedMatch?.params.id ??
        (isChatId(inboxMatch?.params.id) ? inboxMatch?.params.id : undefined) ??
        (isChatId(innerMatch?.params.id) ? innerMatch?.params.id : undefined);

    const inbox = useChatList("inbox");

    const initialUser = (location.state as { initialUser?: UserMinimal } | null)?.initialUser;
    const isNewChat = location.pathname.startsWith(routes.chat.new);
    const isConversationActive = Boolean(activeChatId);
    const isRightPaneActive = isConversationActive || isNewChat;

    const chatsData = inbox.data ?? [];
    const isLoading = inbox.isLoading;

    if (initialUser && !isNewChat && !isConversationActive) {
        if (isLoading) {
            return (
                <div className="flex h-screen items-center justify-center">
                    <Spinner />
                </div>
            );
        }

        const existingChat = chatsData.find((chat) =>
            chat.participants.some((p) => p.user.id === initialUser.id) && chat.type === "DIRECT"
        );

        if (existingChat) {
            return <Navigate to={paths.private.chat.inbox(existingChat.id)} replace />;
        }

        return <Navigate to={paths.private.chat.new} replace state={{ initialUser }} />;
    }

    return (
        <section
            id={sectionId}
            className="flex h-full w-full overflow-hidden bg-background"
        >
            {/* Left column: the list for the current folder */}
            <div
                className={`
                    w-full md:w-90 lg:w-100 xl:w-105 shrink-0 md:border-r border-border h-full flex flex-col overflow-hidden
                    ${isRightPaneActive ? 'hidden md:flex' : 'flex'}
                `}
            >
                {folder === "inbox" ? (
                    <Chats chats={chatsData} isLoading={isLoading} activeChatId={activeChatId} />
                ) : (
                    <ChatFolderList folder={folder} activeChatId={activeChatId} />
                )}
            </div>

            {/* Right column: conversation / new chat / empty placeholder */}
            <div
                className={`
                    flex-1 h-full flex flex-col min-w-0 overflow-hidden bg-background
                    ${isRightPaneActive ? 'flex' : 'hidden md:flex'}
                `}
            >
                <Outlet context={{ chats: chatsData, isLoading, folder }} />
            </div>

            {/* Mobile bottom bar: only on the inbox list */}
            {!isRightPaneActive && folder === "inbox" && (
                <div className="md:hidden fixed bottom-0 w-full z-50 h-10 bg-background">
                    <BottomBar />
                </div>
            )}
        </section>
    );
};

export default ChatsLayout;
