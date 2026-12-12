import { paths } from "@/settings/routes";
import type { Notification } from "../types";

/** Where clicking a notification goes, built from its target. Null = not a link. */
export function targetLink(notification: Notification): string | null {
    const target = notification.target;
    if (!target?.id) {
        // Follow notices point at the actor's profile.
        const actor = notification.actors?.[0];
        return actor?.username ? paths.private.user.profile(actor.username) : null;
    }
    switch (target.type) {
        case "post":
            return target.username ? paths.private.user.posts.detail(target.username, target.id) : null;
        case "club":
            return target.slug ? paths.public.club.slug(target.slug) : null;
        case "user": {
            // Target is the followed account (me); the interesting profile is the actor's.
            const actor = notification.actors?.[0];
            return actor?.username ? paths.private.user.profile(actor.username) : null;
        }
        default:
            return null;
    }
}
