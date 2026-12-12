import type { FollowRequest } from "@campus/api";
import { getTimeAgo } from "@/utils/format-date";
import { useSentFollowRequests } from "../hooks/connections.hooks";
import { FollowButton } from "./follow-button";
import { PeopleList } from "./people-list";
import { PersonRow } from "./person-row";

/** Requests you sent that haven't been answered; "Requested" cancels one. */
export function SentRequestsList() {
  const sent = useSentFollowRequests();
  return (
    <PeopleList<FollowRequest>
      {...sent}
      emptyTitle="No pending requests"
      emptyDescription="Requests you send to private accounts wait here until they answer."
      keyOf={(r) => r.id}
      renderItem={(r) => (
        <PersonRow
          user={r.user}
          meta={getTimeAgo(r.requested_at)}
          actions={r.user.id && r.user.username
            ? <FollowButton userId={r.user.id} username={r.user.username} initialState="requested" size="sm" />
            : null}
        />
      )}
    />
  );
}

export default SentRequestsList;
