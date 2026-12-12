import { useState } from "react";
import { Button } from "design/components/ui/button";
import { Spinner } from "design/components/ui/spinner";
import { toast } from "design/components/ui/toast";
import { useRequireAuth } from "@/guards/guard";
import { useRelationship } from "../hooks/connections.hooks";
import { useFollowMutation, useUnfollowMutation } from "../mutations";
import { errorMessage } from "../utils/errors";
import { followButtonLabel, followVariant, type FollowState } from "../utils/follow-state";
import { ConfirmDialog } from "./confirm-dialog";

type Props = {
  userId: string;
  username: string;
  /** What the page already knows (profile/list `follow_status`); the cached relationship wins once there is one. */
  initialState?: FollowState;
  followsYou?: boolean;
  className?: string;
  size?: "sm" | "default" | "lg";
};

/**
 * Follow · Requested · Following. Following asks before unfollowing;
 * Requested cancels the request.
 */
export function FollowButton({ userId, username, initialState = "none", followsYou = false, className, size = "default" }: Props) {
  const { requireAuth } = useRequireAuth();
  const { data: rel } = useRelationship(userId, false); // read the cache only
  const [confirm, setConfirm] = useState(false);
  const onError = (e: unknown) => toast.add({ title: errorMessage(e), type: "error" });
  const follow = useFollowMutation({ onError });
  const unfollow = useUnfollowMutation({ onError });

  const state: FollowState = rel?.following ?? initialState;
  const busy = follow.isPending || unfollow.isPending;

  const onClick = () => {
    if (!requireAuth("follow")) return;
    if (state === "following") return setConfirm(true);
    if (state === "requested") return unfollow.mutate(userId);
    follow.mutate(userId);
  };

  return (
    <>
      <Button variant={followVariant[state]} className={className} size={size} onClick={onClick} disabled={busy}>
        {busy ? <Spinner /> : followButtonLabel(state, rel ? rel.followed_by === "following" : followsYou)}
      </Button>
      <ConfirmDialog
        open={confirm}
        onOpenChange={setConfirm}
        title={`Unfollow @${username}?`}
        confirmText="Unfollow"
        onConfirm={() => unfollow.mutate(userId, { onSuccess: () => setConfirm(false) })}
      />
    </>
  );
}

export default FollowButton;
