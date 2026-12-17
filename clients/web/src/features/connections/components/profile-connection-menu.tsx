import { useState } from "react";
import { Button } from "design/components/ui/button";
import {
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuSeparator,
} from "design/components/ui/dropdown-menu";
import { toast } from "design/components/ui/toast";
import ResponsiveDropDownMenu from "@/shared/components/responsive-dropdown-menu";
import { useRelationship } from "../hooks/connections.hooks";
import {
  useBlockMutation,
  useRemoveFollowerMutation,
  useUnblockMutation,
} from "../mutations";
import { errorMessage } from "../utils/errors";
import { ConfirmDialog } from "./confirm-dialog";
import { CircleEllipsis } from "lucide-react";
import { AlertCircleIcon, BanIcon, InfoIcon, Link02Icon, UserMinus01Icon, UserRemove01Icon } from "@hugeicons/core-free-icons";
import { HugeiconsIcon } from "@hugeicons/react";
import ResponsiveDialog from "@/shared/components/responsive-dialog";
import AboutProfile from "@/features/user/components/profile/about-profile";

type Props = { userId: string; username: string; joined_at: string; avatar: string; name?: string; };

/** The "…" on someone's profile: remove follower, block / unblock. */
export function ProfileConnectionMenu({ userId, username, joined_at, avatar, name }: Props) {
  const [open, setOpen] = useState(false);
  const [openAboutProfile, setOpenAboutProfile] = useState(false);
  const [confirmBlock, setConfirmBlock] = useState(false);
  const { data: rel } = useRelationship(userId);
  const onError = (e: unknown) =>
    toast.add({ title: errorMessage(e), type: "error" });
  const done = (title: string) => () => toast.add({ title, type: "success" });
  const block = useBlockMutation({
    onError,
    onSuccess: done(`Blocked @${username}.`),
  });
  const unblock = useUnblockMutation({
    onError,
    onSuccess: done(`Unblocked @${username}.`),
  });
  const remove = useRemoveFollowerMutation({
    onError,
    onSuccess: done(`Removed @${username} from your followers.`),
  });

  const onCopy = () => {
    navigator.clipboard.writeText(window.location.href);
    toast.add({ title: "Copied", type: "success" });
  };

  return (
    <>
      <ResponsiveDropDownMenu
        open={open}
        onOpenChange={setOpen}
        trigger={
          <Button
            variant="ghost"
            size="lg"
            className="rounded-full"
            aria-label="More"
          >
            <CircleEllipsis className="size-5 transition-transform duration-200" />
          </Button>
        }
      >
        <DropdownMenuGroup>
          <DropdownMenuItem
            onClick={() => onCopy()}
            variant="default"
            className={"cursor-pointer p-4"}
          >
            <HugeiconsIcon icon={Link02Icon} />
            Copy link
          </DropdownMenuItem>
          <DropdownMenuItem
            onClick={() => setOpenAboutProfile(!openAboutProfile)}
            variant="default"
            className={"cursor-pointer p-4"}
          >
            <HugeiconsIcon icon={InfoIcon} />
            About this profile
          </DropdownMenuItem>
          <DropdownMenuSeparator />
          <DropdownMenuItem
            onClick={() => { }}
            variant="destructive"
            className={"cursor-pointer p-4"}
          >
            <HugeiconsIcon icon={AlertCircleIcon} />
            Report
          </DropdownMenuItem>
          {rel && rel.followed_by !== "none" && (
            <DropdownMenuItem
              variant="destructive"
              className="p-4 cursor-pointer"
              onClick={() => remove.mutate(userId)}
            >
              <HugeiconsIcon icon={UserRemove01Icon} />
              Remove follower
            </DropdownMenuItem>
          )}
          {rel && rel.is_blocked ? (
            <DropdownMenuItem
              className="p-4 cursor-pointer"
              onClick={() => unblock.mutate(userId)}
            >
              <HugeiconsIcon icon={UserMinus01Icon} />
              Unblock
            </DropdownMenuItem>
          ) : (
            <DropdownMenuItem
              variant="destructive"
              className="p-4 cursor-pointer"
              onClick={() => setConfirmBlock(true)}
            >
              <HugeiconsIcon icon={BanIcon} />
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
        onConfirm={() =>
          block.mutate(userId, { onSuccess: () => setConfirmBlock(false) })
        }
      />
      <ResponsiveDialog
        showCloseButton={false}
        open={openAboutProfile}
        onOpenChange={setOpenAboutProfile}
      >
        <AboutProfile username={username} name={name as string} joined_at={joined_at} avatar={avatar} />
      </ResponsiveDialog>
    </>
  );
}

export default ProfileConnectionMenu;
