import { userInitial, userLabel } from '@/utils/unavailable-user';
import type { UserMinimal } from '@campus/api';
import { Avatar, AvatarFallback, AvatarGroup, AvatarGroupCount, AvatarImage } from 'design/components/ui/avatar';
import { cn } from 'design/lib/utils';
import type React from 'react';

type AvatarSize = NonNullable<React.ComponentProps<typeof Avatar>["size"]>;

type Props = {
    users: UserMinimal[];
    /** Most avatars drawn; the rest become a "+N" bubble. */
    max?: number;
    size?: AvatarSize;
    className?: string;
};

const UserAvatar = ({ user, size }: { user: UserMinimal; size: AvatarSize }) => (
    <Avatar size={size} title={userLabel(user)}>
        <AvatarImage src={user.avatar ?? undefined} alt={userLabel(user)} />
        <AvatarFallback>{userInitial(user)}</AvatarFallback>
    </Avatar>
);

/**
 * One user: a single avatar. Several: up to `max` (3) overlapping bubbles,
 * plus a "+N" bubble for the rest.
 */
const AppAvatarGroup = ({ users, max = 3, size = "lg", className }: Props) => {
    if (users.length === 0) return null;
    if (users.length === 1) {
        return (
            <div className={className}>
                <UserAvatar user={users[0]} size={size} />
            </div>
        );
    }
    const shown = users.slice(0, max);
    const hidden = users.length - shown.length;
    return (
        <AvatarGroup className={`${cn(className)}`}>
            {shown.map((user, i) => (
                <UserAvatar key={user.id ?? `unavailable-${i}`} user={user} size={size} />
            ))}
            {hidden > 0 && <AvatarGroupCount aria-label={`${hidden} more`}>+{hidden}</AvatarGroupCount>}
        </AvatarGroup>
    );
};

export default AppAvatarGroup;
