import NavigateButtons from '@/shared/components/navigate-buttons';
import { usePageHeader } from '@/shared/hooks/use-page-header';
import { Avatar, AvatarFallback, AvatarImage } from 'design/components/ui/avatar';
import { Button } from 'design/components/ui/button';
import { Empty, EmptyDescription, EmptyHeader, EmptyTitle } from 'design/components/ui/empty';
import { Spinner } from 'design/components/ui/spinner';
import { toast } from 'design/components/ui/toast';
import { Link } from 'react-router-dom';
import React from 'react'
import { paths } from '@/settings/routes';
import { useBlockedProfiles } from '@/features/user/hooks/settings.hooks';
import { useUnblockMutation } from '@/features/user/mutations/settings';
import { isAvailable, type LinkableUser } from "@/utils/unavailable-user";

/** Profiles I blocked, with Unblock. me/privacy/blocked/. */
const BlockedUsers = () => {
    const pageHeader = usePageHeader()
    const { data: rows, isLoading } = useBlockedProfiles();
    const unblock = useUnblockMutation();

    React.useEffect(() => {
        const id = pageHeader.push(
            <>
                <div className="flex items-center gap-4">
                    <NavigateButtons
                        hideForward
                    />
                    <h1 className="text-lg font-semibold">Blocked Users</h1>
                </div>
            </>
        );

        return () => {
            pageHeader.pop(id)
        };
    }, [pageHeader.push, pageHeader.pop]);

    if (isLoading) return <Spinner className="mx-auto" />;

    if (!rows?.length) {
        return (
            <Empty>
                <EmptyHeader>
                    <EmptyTitle>No blocked profiles</EmptyTitle>
                    <EmptyDescription>
                        People you block can't see your profile, follow you or message you.
                    </EmptyDescription>
                </EmptyHeader>
            </Empty>
        );
    }

    return (
        <ul className="flex flex-col gap-3">
            {rows.filter((row) => isAvailable(row.user)).map(({ user: maybeUser, blocked_at }) => { const user = maybeUser as LinkableUser; return (
                <li key={user.id} className="flex items-center justify-between gap-3">
                    <Link to={paths.private.user.profile(user.username)} className="flex items-center gap-3 min-w-0">
                        <Avatar>
                            {user.avatar && <AvatarImage src={user.avatar} alt="" />}
                            <AvatarFallback>{(user.name || user.username).slice(0, 1).toUpperCase()}</AvatarFallback>
                        </Avatar>
                        <span className="flex flex-col min-w-0">
                            <span className="font-medium truncate">{user.name || user.username}</span>
                            <span className="text-sm text-muted-foreground truncate">
                                @{user.username} · blocked {new Date(blocked_at).toLocaleDateString()}
                            </span>
                        </span>
                    </Link>
                    <Button
                        variant="outline"
                        disabled={unblock.isPending && unblock.variables === user.id}
                        onClick={() =>
                            unblock.mutate(user.id, {
                                onSuccess: () => toast.add({ type: "success", description: `Unblocked @${user.username}.` }),
                                onError: () => toast.add({ type: "error", description: "Couldn't unblock. Try again." }),
                            })
                        }
                    >
                        Unblock
                    </Button>
                </li>
            ); })}
        </ul>
    )
}

export default BlockedUsers
