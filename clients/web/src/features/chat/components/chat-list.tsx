import ChatBox from './chat-box'
import { type ChatFolder, type ChatResponse } from '../http/chat.http';
import { useNavigate } from 'react-router-dom';
import { paths } from '@/settings/routes';
import { useSession } from '@/features/auth/hooks';
import { ChatContextMenu } from './chat-context-menu';

type ChatListProps = {
    chats: ChatResponse[];
    /** which list this is; opening a chat keeps this list in the sidebar */
    folder?: ChatFolder;
    activeChatId?: string;
};

const ChatList = ({ chats, folder = "inbox", activeChatId }: ChatListProps) => {
    const navigate = useNavigate();
    const { data: session } = useSession();
    const currentUserId = session?.data?.user?.id;

    return (
        <div className='flex flex-col gap-.5 rounded-2xl px-4'>
            {chats?.map((chat: ChatResponse) => (
                // The click handler sits inside the trigger, so clicks in the
                // menu or its confirm dialog (portaled, but still React
                // children) don't open the chat.
                <ChatContextMenu key={chat.id} chat={chat} folder={folder} trigger={
                    <div className="cursor-pointer" onClick={() => {
                        navigate(paths.private.chat.folderInbox(folder, chat.id))
                    }}>
                        <ChatBox chat={chat} currentUserId={currentUserId} isActive={chat.id === activeChatId} />
                    </div>
                } />
            ))}
        </div>
    )
}

export default ChatList
