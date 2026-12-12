import { FollowButton, RequestActions, toFollowState, useRelationship } from "@/features/connections";
import type { Notification } from "../../types";

/**
 * Under a follow-request notice: Confirm/Delete while it's pending, then a
 * Follow back button. Read from the live relationship (not the notice), so
 * it's right after accepting elsewhere. Logic from the connections rework.
 */
function RequestState({ userId, username }: { userId: string; username: string }) {
    const { data: rel } = useRelationship(userId);
    if (!rel) return null;
    if (rel.followed_by === "requested") return <div className="flex gap-2"><RequestActions userId={userId} /></div>;
    if (rel.followed_by === "following") {
        return rel.following === "following"
            ? <p className="text-sm text-muted-foreground">Accepted</p>
            : <FollowButton userId={userId} username={username} initialState={toFollowState(null)} followsYou size="sm" />;
    }
    return <p className="text-sm text-muted-foreground">Request removed</p>;
}

export function FollowRequestActions({ notification }: { notification: Notification }) {
    const actor = notification.actors?.[0];
    if (notification.actor_count !== 1 || !actor?.id || !actor.username) return null;
    return <RequestState userId={actor.id} username={actor.username} />;
}

export default FollowRequestActions;
