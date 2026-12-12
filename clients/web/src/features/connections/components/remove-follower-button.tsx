import { useState } from "react";
import { Button } from "design/components/ui/button";
import { toast } from "design/components/ui/toast";
import { useRemoveFollowerMutation } from "../mutations";
import { errorMessage } from "../utils/errors";
import { ConfirmDialog } from "./confirm-dialog";

/** "Remove" on your own followers list. */
export function RemoveFollowerButton({ userId, username }: { userId: string; username: string }) {
  const [open, setOpen] = useState(false);
  const remove = useRemoveFollowerMutation({ onError: (e) => toast.add({ title: errorMessage(e), type: "error" }) });
  return (
    <>
      <Button size="sm" variant="outline" onClick={() => setOpen(true)} disabled={remove.isPending}>Remove</Button>
      <ConfirmDialog
        open={open}
        onOpenChange={setOpen}
        title={`Remove @${username}?`}
        description="They won't be told. They'd have to follow you again to see your posts if your account is private."
        confirmText="Remove"
        onConfirm={() => remove.mutate(userId, { onSuccess: () => setOpen(false) })}
      />
    </>
  );
}

export default RemoveFollowerButton;
