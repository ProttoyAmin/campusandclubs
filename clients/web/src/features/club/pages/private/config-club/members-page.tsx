import { useClubConfigOutlet } from "@/features/club/context/club-layout-context";
import { useMembers } from "@/features/club/hooks/membership.hooks";
import {
  Avatar,
  AvatarImage,
  AvatarFallback,
} from "design/components/ui/avatar";
import EmptyState from "@/shared/components/empty-state";
import { HugeiconsIcon } from "@hugeicons/react";
import { ArrowRight01Icon, UsersRoundIcon } from "@hugeicons/core-free-icons";
import { DataTable } from "design/components/ui/data-table";
import { membersTableColumns, roleFilterOptions } from "@/features/club/components/club/members-table-columns";
import { useIsMobile } from "design/hooks/use-mobile";
import React from "react";
import { useNavigate } from "react-router-dom";
import { useClubAccess } from "@/features/club/access";
import { useSession } from "@/features/auth/hooks";
import { useMemberSelection } from "@/features/club/hooks/use-member-selection";
import type { BulkAction } from "@/features/club/hooks/use-bulk-moderation";
import MembersSelectionSnackbar, { type SelectionAction } from "@/features/club/components/club/members-selection-snackbar";
import BulkModerationDialog from "@/features/club/components/club/bulk-moderation-dialog";
import SendMemberEmailDialog from "@/features/club/components/club/send-member-email-dialog";
import MemberDrawer from "@/features/club/components/membership/member-drawer";

const ClubMembersPage = () => {
  const navigate = useNavigate();
  const isMobile = useIsMobile();
  const { club } = useClubConfigOutlet();
  const { data, isLoading } = useMembers(club?.id);
  const { can } = useClubAccess();
  const { data: session } = useSession();
  const currentUserId = session?.data?.authenticated ? session.data.user?.id : undefined;

  const members = React.useMemo(() => data?.results?.members ?? [], [data]);

  // Selection and what's open on top of the table.
  const selection = useMemberSelection(members);
  const [bulkAction, setBulkAction] = React.useState<BulkAction | null>(null);
  const [emailOpen, setEmailOpen] = React.useState(false);
  /** You and the owner can't be kicked, banned or timed out. */
  const moderatable = React.useMemo(
    () => selection.selected.filter((m) => !m.is_owner && m.user_id !== currentUserId),
    [selection.selected, currentUserId],
  );
  const onSelectionAction = (action: SelectionAction) => {
    if (action === "email") setEmailOpen(true);
    else setBulkAction(action);
  };
  const sessionUser = session?.data?.authenticated ? session.data.user : undefined;
  const roleOptions = React.useMemo(() => roleFilterOptions(members), [members]);
  /**
   * Checkboxes, the selection bar and its dialogs only exist for members who
   * can act on a selection: "Send emails" (implied by "Manage members" and
   * "Administrator"). Ban / kick / timeout in the bar still need their own
   * permissions.
   */
  const selectable = can("emails.send");
  const columns = React.useMemo(
    () =>
      membersTableColumns({
        roleOptions,
        clubId: club.id,
        currentUserId,
        leaveRequestsEnabled: Boolean(club.preferences?.leave_application),
        showEmail: can("club.admin"),
        selectable,
      }),
    [roleOptions, club.id, currentUserId, club.preferences?.leave_application, can, selectable],
  );

  if (!data && isLoading) {
    return <>Loading...</>;
  }

  if (!data || members.length === 0) {
    return (
      <div className="w-full">
        <EmptyState
          title="No Members"
          description="No members joined yet"
          icon={<HugeiconsIcon icon={UsersRoundIcon} />}
        />
      </div>
    );
  }

  if (isMobile) {
    return (
      <>
        <pre>{JSON.stringify(data, null, 3)}</pre>
        <div className="rounded-md border divide-y divide-border">
          <MemberDrawer />
          {members.map((member, index) => (
            <div
              key={member.id}
              className={`w-full flex justify-between items-center p-4 ${index !== members.length - 1 ? "border-border/50 border-b" : ""}`}
            >
              <div className="flex items-center gap-2.5">
                <Avatar className="size-8">
                  <AvatarImage src={member.avatar ?? undefined} />
                  <AvatarFallback>
                    {member.username[0].toUpperCase()}
                  </AvatarFallback>
                </Avatar>
                <div className="">
                  <p className="font-semibold text-sm">{member.username}</p>
                  <p className="text-muted-foreground text-xs">
                    {member.role_details.filter((role) => !role.is_everyone).map((role) => role.name).join(", ")}
                  </p>
                </div>
              </div>
              <HugeiconsIcon icon={ArrowRight01Icon} className="size-5" />
            </div>
          ))}
        </div>
      </>
    );
  }

  return (
    <div className="min-h-0 overflow-y-auto">
      <DataTable
        columns={columns}
        data={members}
        getRowId={(member) => member.id}
        {...(selectable
          ? { rowSelection: selection.rowSelection, onRowSelectionChange: selection.setRowSelection }
          : { enableRowSelection: false })}
        searchColumn="username"
        searchPlaceholder="Search by username…"
        onRowClick={(member) => navigate(`/clubs/${club?.slug}/members/${member.username}`)}
        emptyMessage="No members match your search."
        footer={
          <p className="text-center text-sm text-muted-foreground">
            Showing {members.length} of {data.count} members
          </p>
        }
      />

      {selectable && (
        <>
          <MembersSelectionSnackbar
            count={selection.count}
            skipped={selection.count - moderatable.length}
            onAction={onSelectionAction}
            onClear={selection.clear}
          />

          <BulkModerationDialog
            clubId={club?.id ?? ""}
            action={bulkAction}
            members={moderatable}
            onClose={() => setBulkAction(null)}
            onDone={(succeeded) => {
              // Kicked / banned members leave the list; timed-out ones stay selected.
              if (bulkAction !== "timeout") selection.deselect(succeeded.map((m) => m.id));
            }}
          />

          <SendMemberEmailDialog
            open={emailOpen}
            onOpenChange={setEmailOpen}
            clubSlug={club?.slug ?? ""}
            members={selection.selected}
            sender={sessionUser ? { name: sessionUser.username, email: sessionUser.email ?? undefined } : undefined}
          />
        </>
      )}
    </div>
  );
};

export default ClubMembersPage;
