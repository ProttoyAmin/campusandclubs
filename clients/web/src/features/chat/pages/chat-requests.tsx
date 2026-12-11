import EmptyState from "@/shared/components/empty-state";
import ChatList from "../components/chat-list";
import { useChatList } from "../queries";
import { useNavigate } from "react-router-dom";
import { routes } from "@/settings/routes";
import { Button } from "design/components/ui/button";
import { ArrowLeftIcon } from "lucide-react";
import { Spinner } from "design/components/ui/spinner";
import type { ChatFolder } from "../http/chat.http";

const COPY: Record<Exclude<ChatFolder, "inbox">, { title: string; description: string; emptyTitle: string; emptyDescription: string }> = {
    requests: {
        title: "Message requests",
        description: "Messages from people you may know",
        emptyTitle: "No message requests",
        emptyDescription: "You don't have any message requests right now.",
    },
    archived: {
        title: "Archived",
        description: "Chats you've archived",
        emptyTitle: "No archived chats",
        emptyDescription: "Archived chats show up here. A new message moves a chat back to your inbox.",
    },
};

type Props = {
    folder?: Exclude<ChatFolder, "inbox">;
    activeChatId?: string;
};

/**
 * The sidebar list for a non-inbox folder (requests, archived). It stays in
 * the sidebar while a chat from it is open; the back button returns to the inbox.
 */
const ChatFolderList = ({ folder = "requests", activeChatId }: Props) => {
    const { data, isLoading } = useChatList(folder);
    const navigate = useNavigate();
    const copy = COPY[folder];

    return (
        <div className="flex flex-col h-full overflow-hidden">
            <div className="flex items-center gap-3 p-4 border-b shrink-0 sticky top-0 bg-background/80 backdrop-blur z-10">
                <Button
                    size="icon"
                    variant="ghost"
                    className="rounded-full"
                    onClick={() => navigate(routes.chat.chats)}
                    aria-label="Back to chats"
                >
                    <ArrowLeftIcon className="size-5" />
                </Button>
                <div>
                    <h2 className="text-lg font-semibold leading-tight">{copy.title}</h2>
                    <p className="text-xs text-muted-foreground">{copy.description}</p>
                </div>
            </div>

            <div className="flex-1 overflow-y-auto">
                {isLoading ? (
                    <div className="flex items-center justify-center p-8">
                        <Spinner />
                    </div>
                ) : (data?.length ?? 0) > 0 ? (
                    <div className="mt-2">
                        <ChatList chats={data ?? []} folder={folder} activeChatId={activeChatId} />
                    </div>
                ) : (
                    <div className="p-8">
                        <EmptyState title={copy.emptyTitle} description={copy.emptyDescription} />
                    </div>
                )}
            </div>
        </div>
    );
};

export default ChatFolderList;
