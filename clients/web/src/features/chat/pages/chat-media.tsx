import React from 'react';
import { useParams } from 'react-router-dom';
import { Button } from 'design/components/ui/button';
import { Skeleton } from 'design/components/ui/skeleton';
import { usePageHeader } from '@/shared/hooks/use-page-header';
import NavigateButtons from '@/shared/components/navigate-buttons';
import { MessageMediaGrid } from '../components/message/message-media';
import { useChatMedia } from '../queries';
import { formatDay } from '../utils';

/** Every attachment sent in the chat, newest first, grouped by message. */
const ChatMedia = () => {
    const { id } = useParams();
    const pageHeader = usePageHeader();
    const { messages, isLoading, hasNextPage, isFetchingNextPage, fetchNextPage } = useChatMedia(id);

    React.useEffect(() => {
        const headerId = pageHeader.push(
            <div className="flex items-center gap-2.5">
                <NavigateButtons hideForward />
                <h1 className="text-lg font-semibold">Media</h1>
            </div>,
        );
        return () => pageHeader.pop(headerId);
    }, [pageHeader.push, pageHeader.pop]);

    if (isLoading) {
        return (
            <div className="grid grid-cols-2 gap-2 p-4 sm:grid-cols-3">
                {Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="aspect-square rounded-xl" />)}
            </div>
        );
    }

    if (messages.length === 0) {
        return (
            <div className="p-10 text-center">
                <p className="font-medium">No media yet</p>
                <p className="text-sm text-muted-foreground">Photos, videos and files sent in this chat show up here.</p>
            </div>
        );
    }

    return (
        <div className="h-full overflow-y-auto">
            <div className="mx-auto flex w-full max-w-2xl flex-col gap-4 px-4 py-4">
                {messages.map((message) => (
                    <div key={message.id} className="flex flex-col gap-1.5">
                        <p className="text-xs text-muted-foreground">
                            {message.sender?.username ? `@${message.sender.username} · ` : ''}
                            {formatDay(message.created_at)}
                        </p>
                        <MessageMediaGrid media={message.media} />
                    </div>
                ))}
                {hasNextPage && (
                    <Button variant="ghost" disabled={isFetchingNextPage} onClick={() => fetchNextPage()}>
                        {isFetchingNextPage ? 'Loading…' : 'Load more'}
                    </Button>
                )}
            </div>
        </div>
    );
};

export default ChatMedia;
