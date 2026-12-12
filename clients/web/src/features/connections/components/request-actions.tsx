import { Button } from "design/components/ui/button";
import { toast } from "design/components/ui/toast";
import { useAcceptRequestMutation, useRejectRequestMutation } from "../mutations";
import { errorMessage } from "../utils/errors";

/** Confirm / Delete for one follow request (by the requester's id). */
export function RequestActions({ userId, size = "sm" }: { userId: string; size?: "sm" | "default" }) {
  const onError = (e: unknown) => toast.add({ title: errorMessage(e), type: "error" });
  const accept = useAcceptRequestMutation({ onError });
  const reject = useRejectRequestMutation({ onError });
  const busy = accept.isPending || reject.isPending;

  return (
    <>
      <Button size={size} onClick={() => accept.mutate(userId)} disabled={busy}>Confirm</Button>
      <Button size={size} variant="outline" onClick={() => reject.mutate(userId)} disabled={busy}>Delete</Button>
    </>
  );
}

export default RequestActions;
