import { useRoleLayoutOutlet } from "@/features/club/context/club-layout-context";
import { Cancel01Icon } from "@hugeicons/core-free-icons";
import { HugeiconsIcon } from "@hugeicons/react";
import React, { useState } from "react";
import { Link } from "react-router-dom";
import { paths } from "@/settings/routes";
import {
    Avatar,
    AvatarImage,
    AvatarFallback,
} from "design/components/ui/avatar";
import { Button } from "design/components/ui/button";
import { Input } from "design/components/ui/input";
import EmptyState from "@/shared/components/empty-state";
import ResponsiveDialog from "@/shared/components/responsive-dialog";
import AddMembersToRole from "../../../../components/club/add-members-to-role";
import type { Member } from "@/features/club/http/membership.http";
import { useAssignRoleMutation, useUnassignRoleMutation } from "@/features/club/mutations/role.mutations";
import { toast } from "design/components/ui/toast";
import { apiErrorMessage } from "@/features/club/components/forms/settings-save-bar";
import { userLabel } from "@/utils/unavailable-user";

type MemberRow = {
    key: string;
    username: string;
    avatar: string | null | undefined;
    /** Draft only: membership id to drop from the selection. */
    draftId?: string;
    /** Saved roles: the member's user id, to take the role away. */
    userId?: string;
};

const RoleMembers = () => {
    const { role, club, editedRole, isDraft, draftMembers, setDraftMembers } =
        useRoleLayoutOutlet();
    const [search, setSearch] = useState("");
    const [open, setOpen] = useState(false);
    // Selection inside the dialog; only applied to the draft on "Save".
    const [pending, setPending] = useState<Member[]>([]);

    // Saved roles list their memberships; a draft lists the members picked so far.
    const rows: MemberRow[] = isDraft
        ? draftMembers.map((m) => ({
            key: m.id,
            username: m.username,
            avatar: m.avatar,
            draftId: m.id,
        }))
        : (role?.memberships ?? []).map((m) => ({
            key: String(m.id),
            username: userLabel(m.member),
            avatar: m.member.avatar,
            userId: String(m.member.id),
        }));
    const color = (isDraft ? editedRole?.color : role?.color) ?? "transparent";

    const filteredMemberships = rows.filter((row) =>
        row.username.toLowerCase().includes(search.toLowerCase()),
    );

    // Who already has the role (user ids), so the picker doesn't offer them.
    const assignedUserIds = React.useMemo(
        () => new Set(isDraft
            ? draftMembers.map((m) => String(m.user_id))
            : (role?.memberships ?? []).map((m) => String(m.member.id))),
        [isDraft, draftMembers, role?.memberships],
    );

    // Saved roles: the cache updates at once and rolls back if this fails.
    const assignRole = useAssignRoleMutation(club?.id ?? "", role?.id ?? "", club?.slug ?? "", {
        onSuccess: (result) => {
            const count = result.assigned.length;
            toast.add({ title: `Role given to ${count} member${count === 1 ? "" : "s"}`, type: "success" });
        },
        onError: (error) => {
            toast.add({ title: "Couldn't assign the role", description: apiErrorMessage(error), type: "error" });
        },
    });

    const unassignRole = useUnassignRoleMutation(club?.id ?? "", role?.id ?? "", club?.slug ?? "", {
        onError: (error) => {
            toast.add({ title: "Couldn't remove the role", description: apiErrorMessage(error), type: "error" });
        },
    });

    const removeMember = (row: MemberRow) => {
        if (row.draftId) removeDraftMember(row.draftId);
        else if (row.userId && role) unassignRole.mutate([row.userId]);
    };

    const closeDialog = () => {
        setPending([]);
        setOpen(false);
    };

    const applyPending = () => {
        if (pending.length === 0) return closeDialog();
        if (isDraft) {
            // A new role: members are assigned when the role is created.
            setDraftMembers((current) => {
                const byId = new Map(current.map((m) => [m.id, m]));
                pending.forEach((m) => byId.set(m.id, m));
                return [...byId.values()];
            });
        } else if (role) {
            assignRole.mutate(pending);
        }
        closeDialog();
    };

    const removeDraftMember = (id: string) =>
        setDraftMembers((current) => current.filter((m) => m.id !== id));

    // A unit-only role is held inside a unit, so it's given from that unit.
    if ((editedRole?.scope ?? role?.scope) === "unit") {
        return (
            <EmptyState
                title="Given inside a unit"
                description="This role only applies inside a unit. Open a unit on the Units page to give it to its members."
            >
                {club?.slug && (
                    <Button variant="outline" render={<Link to={paths.private.club.units(club.slug)} />}>
                        Go to Units
                    </Button>
                )}
            </EmptyState>
        );
    }

    return (
        <div className="space-y-4">
            {/* Rendered once regardless of empty state */}
            <div className="flex gap-2.5">
                <Input
                    placeholder="Search members..."
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                />
                <ResponsiveDialog
                    open={open}
                    onOpenChange={setOpen}
                    trigger={<Button>Add members</Button>}
                    showCloseButton={false}
                >
                    <AddMembersToRole
                        clubId={club.id}
                        onChange={setPending}
                        assignedUserIds={assignedUserIds}
                    />
                    <div className="w-full flex items-center justify-between gap-2.5">
                        <Button
                            type="button"
                            variant="ghost"
                            className={"w-1/2"}
                            onClick={closeDialog}
                        >
                            Cancel
                        </Button>
                        <Button
                            type="button"
                            variant="outline"
                            className={"w-1/2"}
                            onClick={applyPending}
                            disabled={assignRole.isPending}
                        >
                            Save
                        </Button>
                    </div>
                </ResponsiveDialog>
            </div>

            {/* Single conditional branch below the search box */}
            {filteredMemberships.length === 0 ? (
                <EmptyState
                    title=""
                    description={
                        search
                            ? "No members match your search."
                            : isDraft
                                ? "No members added yet."
                                : "This role has no members."
                    }
                />
            ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 max-h-96 overflow-y-auto rounded-xl divide-y md:divide-y-0">
                    {filteredMemberships.map((membership, index) => (
                        <div
                            key={membership.key}
                            className={`w-full flex justify-between items-center p-4 border-border/50 ${index % 2 === 0 ? "md:border-r" : ""
                                } ${index < filteredMemberships.length - 2 ? "md:border-b" : ""}`}
                        >
                            <div className="flex items-center gap-2.5">
                                <div
                                    className="size-3.5 rounded-full shrink-0"
                                    style={{ backgroundColor: color }}
                                />
                                <div className="flex items-center gap-2.5">
                                    <React.Suspense
                                        fallback={
                                            <div className="size-8 rounded-full bg-muted animate-pulse" />
                                        }
                                    >
                                        <Avatar className="size-8">
                                            <AvatarImage src={membership.avatar ?? undefined} />
                                            <AvatarFallback>
                                                {membership.username[0].toUpperCase()}
                                            </AvatarFallback>
                                        </Avatar>
                                    </React.Suspense>

                                    <p className="font-semibold text-sm">{membership.username}</p>
                                </div>
                            </div>
                            <Button
                                type="button"
                                variant="ghost"
                                size="icon"
                                onClick={() => removeMember(membership)}
                                aria-label={`Remove ${membership.username} from this role`}
                            >
                                <HugeiconsIcon icon={Cancel01Icon} className="size-5" />
                            </Button>
                        </div>
                    ))}
                </div>
            )}
        </div>
    );
};

export default RoleMembers;
