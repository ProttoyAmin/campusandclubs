import type { FollowRequest } from "@campus/api";
import { Button } from "design/components/ui/button";
import { toast } from "design/components/ui/toast";
import { getTimeAgo } from "@/utils/format-date";
import { useFollowRequests } from "../hooks/connections.hooks";
import { useAcceptAllRequestsMutation } from "../mutations";
import { PeopleList } from "./people-list";
import { PersonRow } from "./person-row";
import { RequestActions } from "./request-actions";

/** Requests waiting for you, with Confirm/Delete on each and "Confirm all". */
export function FollowRequestsList() {
  const requests = useFollowRequests();
  const acceptAll = useAcceptAllRequestsMutation({
    onSuccess: (res) => toast.add({ title: `Accepted ${res.accepted} request${res.accepted === 1 ? "" : "s"}.`, type: "success" }),
  });

  return (
    <section className="flex flex-col gap-2">
      {requests.count > 1 && (
        <Button variant="ghost" size="sm" className="self-end" onClick={() => acceptAll.mutate()} disabled={acceptAll.isPending}>
          Confirm all ({requests.count})
        </Button>
      )}
      <PeopleList<FollowRequest>
        {...requests}
        emptyTitle="No follow requests"
        emptyDescription="When someone asks to follow your private account, it shows up here."
        keyOf={(r) => r.id}
        renderItem={(r) => (
          <PersonRow
            user={r.user}
            meta={getTimeAgo(r.requested_at)}
            actions={r.user.id ? <RequestActions userId={r.user.id} /> : null}
          />
        )}
      />
    </section>
  );
}

export default FollowRequestsList;
