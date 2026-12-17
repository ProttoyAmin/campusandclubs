import React from 'react';
import type { UserMinimal } from '@campus/api';
import { Badge } from 'design/components/ui/badge';
import { usePageHeader } from '@/shared/hooks/use-page-header';
import NavigateButtons from '@/shared/components/navigate-buttons';
import { PeopleList } from '@/features/connections/components/people-list';
import { PersonRow } from '@/features/connections/components/person-row';
import { PersonFollowAction } from '@/features/connections/components/person-actions';
import { useDMOutlet } from '../context/use-chat-outlet';
import { useChatMe } from '../hooks/use-chat-me';
import type { ChatParticipant } from '../http/chat.http';

/** Owner first, then admins, then everyone else. */
const rank = (p: ChatParticipant) => (p.is_owner ? 0 : p.is_admin ? 1 : 2);

const ChatMembers = () => {
    const { chat, isLoading } = useDMOutlet();
    const me = useChatMe();
    const pageHeader = usePageHeader();

    React.useEffect(() => {
        const headerId = pageHeader.push(
            <div className="flex items-center gap-2.5">
                <NavigateButtons hideForward />
                <h1 className="text-lg font-semibold">Members</h1>
            </div>,
        );
        return () => pageHeader.pop(headerId);
    }, [pageHeader.push, pageHeader.pop]);

    const members = React.useMemo(
        () => (chat?.participants ?? []).filter((p) => p.status === 'accepted').sort((a, b) => rank(a) - rank(b)),
        [chat],
    );

    return (
        <div className="h-full overflow-y-auto">
            <div className="mx-auto w-full max-w-lg px-2 py-4">
                <PeopleList<ChatParticipant>
                    items={members}
                    isLoading={isLoading}
                    emptyTitle="No members"
                    keyOf={(p) => p.id}
                    renderItem={(p) => {
                        const user = p.user as UserMinimal;
                        const isMe = !!me?.id && user.id === me.id;
                        return (
                            <PersonRow
                                user={user}
                                meta={
                                    (p.is_owner || p.is_admin || isMe) && (
                                        <span className="flex gap-1">
                                            {p.is_owner ? <Badge variant="secondary">Owner</Badge> : p.is_admin && <Badge variant="secondary">Admin</Badge>}
                                            {isMe && <Badge variant="outline">You</Badge>}
                                        </span>
                                    )
                                }
                                actions={isMe ? undefined : <PersonFollowAction user={user} />}
                            />
                        );
                    }}
                />
            </div>
        </div>
    );
};

export default ChatMembers;
