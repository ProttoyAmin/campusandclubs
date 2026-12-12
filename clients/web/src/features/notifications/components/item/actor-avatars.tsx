import { HugeiconsIcon } from "@hugeicons/react";
import { Avatar, AvatarBadge, AvatarFallback, AvatarGroup, AvatarImage } from "design/components/ui/avatar";
import { userInitial } from "@/utils/unavailable-user";
import type { Notification } from "../../types";
import { verbView } from "../verbs";

/** Up to three actor avatars, stacked, with the verb's icon on the first. */
export function ActorAvatars({ notification }: { notification: Notification }) {
    const { icon, tone } = verbView(notification.verb);
    const actors = notification.actors ?? [];

    if (actors.length === 0) {
        return (
            <Avatar size="lg">
                <AvatarFallback><HugeiconsIcon icon={icon} size={20} className={tone} /></AvatarFallback>
            </Avatar>
        );
    }

    const [first, ...rest] = actors;
    return (
        <AvatarGroup>
            <Avatar size="lg">
                <AvatarImage src={first.avatar ?? undefined} />
                <AvatarFallback>{userInitial(first)}</AvatarFallback>
                <AvatarBadge className="bg-background">
                    <HugeiconsIcon icon={icon} size={12} className={tone} />
                </AvatarBadge>
            </Avatar>
            {rest.map((a, i) => (
                <Avatar key={a.id ?? i} size="sm" className="hidden sm:flex">
                    <AvatarImage src={a.avatar ?? undefined} />
                    <AvatarFallback>{userInitial(a)}</AvatarFallback>
                </Avatar>
            ))}
        </AvatarGroup>
    );
}

export default ActorAvatars;
