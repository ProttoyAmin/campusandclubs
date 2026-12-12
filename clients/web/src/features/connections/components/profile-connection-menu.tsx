import { useState } from "react";
import { HugeiconsIcon } from "@hugeicons/react";
import { MoreHorizontalIcon } from "@hugeicons/core-free-icons";
import { Button } from "design/components/ui/button";
import { DropdownMenuGroup, DropdownMenuItem } from "design/components/ui/dropdown-menu";
import { toast } from "design/components/ui/toast";
import ResponsiveDropDownMenu from "@/shared/components/responsive-dropdown-menu";
import { useRelationship } from "../hooks/connections.hooks";
import { useBlockMutation, useRemoveFollowerMutation, useUnblockMutation } from "../mutations";
import { errorMessage } from "../utils/errors";
import { ConfirmDialog } from "./confirm-dialog";

type Props = { userId: string; username: string };

/** The "…" on someone's profile: remove follower, block / unblock. */
export function ProfileConnectionMenu({ userId, username }: Props) {
  const [open, setOpen] = useState(false);
  const [confirmBlock, setConfirmBlock] = useState(false);
  const { data: rel } = useRelationship(userId);
  const onError = (e: unknown) => toast.add({ title: errorMessage(e), type: "error" });
  const done = (title: string) => () => toast.add({ title, type: "success" });
  const block = useBlockMutation({ onError, onSuccess: done(`Blocked @${username}.`) });
  const unblock = useUnblockMutation({ onError, onSuccess: done(`Unblocked @${username}.`) });
  const remove = useRemoveFollowerMutation({ onError, onSuccess: done(`Removed @${username} from your followers.`) });

  return (
    <>
      <ResponsiveDropDownMenu
        open={open}
        onOpenChange={setOpen}
        trigger={<Button variant="outline" size="lg" className="rounded-full" aria-label="More"><HugeiconsIcon icon={MoreHorizontalIcon} /></Button>}
      >
        <DropdownMenuGroup>
          {rel && rel.followed_by !== "none" && (
            <DropdownMenuItem className="p-4 cursor-pointer" onClick={() => remove.mutate(userId)}>
              Remove follower
            </DropdownMenuItem>
          )}
          {rel?.is_blocked ? (
            <DropdownMenuItem className="p-4 cursor-pointer" onClick={() => unblock.mutate(userId)}>
              Unblock
            </DropdownMenuItem>
          ) : (
            <DropdownMenuItem variant="destructive" className="p-4 cursor-pointer" onClick={() => setConfirmBlock(true)}>
              Block
            </DropdownMenuItem>
          )}
        </DropdownMenuGroup>
      </ResponsiveDropDownMenu>
      <ConfirmDialog
        open={confirmBlock}
        onOpenChange={setConfirmBlock}
        title={`Block @${username}?`}
        description="They won't be able to see your profile, follow you or message you. Follows between you are removed. They won't be told."
        confirmText="Block"
        onConfirm={() => block.mutate(userId, { onSuccess: () => setConfirmBlock(false) })}
      />
    </>
  );
}

export default ProfileConnectionMenu;
