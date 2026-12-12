import type { FollowingEnum } from "@campus/api";

/** me → them: "none" · "requested" (waiting for approval) · "following". */
export type FollowState = FollowingEnum;

/** UserMinimal/UserProfile `follow_status` ("pending" | "accepted" | null) as a FollowState. */
export function toFollowState(followStatus: unknown): FollowState {
  if (followStatus === "accepted") return "following";
  if (followStatus === "pending") return "requested";
  return "none";
}

export const followLabel: Record<FollowState, string> = {
  none: "Follow",
  requested: "Requested",
  following: "Following",
};

/** "Follow back" when they follow you and you don't follow them. */
export function followButtonLabel(state: FollowState, followsYou: boolean) {
  return state === "none" && followsYou ? "Follow back" : followLabel[state];
}

export const followVariant: Record<FollowState, "default" | "outline" | "ghost"> = {
  none: "default",
  requested: "ghost",
  following: "outline",
};
