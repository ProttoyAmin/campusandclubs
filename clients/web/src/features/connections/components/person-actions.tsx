import type { UserMinimal } from "@campus/api";
import { FollowButton } from "./follow-button";
import { toFollowState } from "../utils/follow-state";
import { useMeId } from "../hooks/use-me-id";

/** The follow button for someone in a list (nothing for yourself or an unavailable account). */
export function PersonFollowAction({ user }: { user: UserMinimal }) {
  const meId = useMeId();
  if (!user.id || !user.username || user.id === meId) return null;
  return (
    <FollowButton
      userId={user.id}
      username={user.username}
      initialState={toFollowState(user.follow_status)}
      followsYou={user.is_followed_by}
      size="sm"
    />
  );
}

export default PersonFollowAction;
