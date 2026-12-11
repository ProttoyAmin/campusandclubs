import { createDataTableColumnHelper, DataTableColumnHeader } from "design/components/ui/data-table";
import { Avatar, AvatarFallback, AvatarImage } from "design/components/ui/avatar";
import { Badge } from "design/components/ui/badge";
import { Button } from "design/components/ui/button";
import {
    DropdownMenu,
    DropdownMenuCheckboxItem,
    DropdownMenuContent,
    DropdownMenuGroup,
    DropdownMenuItem,
    DropdownMenuLabel,
    DropdownMenuSeparator,
    DropdownMenuTrigger,
} from "design/components/ui/dropdown-menu";
import { FilterIcon } from "@hugeicons/core-free-icons";
import { HugeiconsIcon } from "@hugeicons/react";
import { Timer01Icon } from "@hugeicons/core-free-icons";
import { getTimeAgo } from "@/utils/format-date";
import { InviteCountdown } from "@/features/club/components/club/invite-countdown";
import MemberActions from "@/features/club/components/club/member-actions";
import type { Member, MemberRank, RoleDetails } from "@/features/club/http/membership.http";
import { Checkbox } from "design/components/ui/checkbox";

/** Higher rank sorts after lower in ascending order. */
export const compareRank = (a: MemberRank, b: MemberRank) => a.top - b.top || a.total - b.total;

/** Roles to show for a member: everything except @everyone. */
const assignedRoles = (member: Member): RoleDetails[] =>
    member.role_details.filter((role) => !role.is_everyone);

/** A role offered in the Roles column filter. */
export type RoleFilterOption = Pick<RoleDetails, "id" | "name" | "color">;

/** Every assigned role held by the loaded members (no @everyone), most powerful first. */
export function roleFilterOptions(members: Member[]): RoleFilterOption[] {
    const byId = new Map<string, RoleDetails>();
    // Role ranks come with each member's top_role.
    const rankById = new Map<string, MemberRank>();
    for (const member of members) {
        for (const role of assignedRoles(member)) byId.set(role.id, role);
        if (member.top_role) rankById.set(member.top_role.id, member.top_role.rank);
    }
    const none = { top: 0, total: 0 };
    return [...byId.values()].sort(
        (a, b) =>
            compareRank(rankById.get(b.id) ?? none, rankById.get(a.id) ?? none) ||
            a.name.localeCompare(b.name),
    );
}

/** The bits of a TanStack column the filter header needs. */
type FilterableColumn = {
    getFilterValue: () => unknown;
    setFilterValue: (value: unknown) => void;
};

/**
 * "Roles" header: a menu of the club's roles as checkboxes. Only members
 * holding at least one ticked role are shown (none ticked = everyone).
 */
function RolesFilterHeader({ column, roles }: { column: FilterableColumn; roles: RoleFilterOption[] }) {
    const selected = (column.getFilterValue() as string[] | undefined) ?? [];

    const toggle = (roleId: string, checked: boolean) => {
        const next = checked ? [...selected, roleId] : selected.filter((id) => id !== roleId);
        column.setFilterValue(next.length > 0 ? next : undefined);
    };

    return (
        <DropdownMenu>
            <DropdownMenuTrigger
                render={<Button variant="ghost" size="sm" className="-ml-3 h-8 gap-1" />}
            >
                Roles
                <HugeiconsIcon icon={FilterIcon} className="size-3.5" />
                {selected.length > 0 && (
                    <Badge variant="secondary" className="ml-1 h-4 rounded-sm px-1 text-[10px]">
                        {selected.length}
                    </Badge>
                )}
            </DropdownMenuTrigger>
            <DropdownMenuContent align="start" className="w-56">
                <DropdownMenuGroup>
                    <DropdownMenuLabel>Show members with</DropdownMenuLabel>
                    {roles.length === 0 && (
                        <DropdownMenuItem disabled>No roles</DropdownMenuItem>
                    )}
                    {roles.map((role) => (
                        <DropdownMenuCheckboxItem
                            key={role.id}
                            checked={selected.includes(role.id)}
                            onCheckedChange={(checked) => toggle(role.id, checked === true)}
                        >
                            <span className="size-2 rounded-full" style={{ backgroundColor: role.color }} />
                            {role.name}
                        </DropdownMenuCheckboxItem>
                    ))}
                </DropdownMenuGroup>
                {selected.length > 0 && (
                    <>
                        <DropdownMenuSeparator />
                        <DropdownMenuItem onClick={() => column.setFilterValue(undefined)}>
                            Clear filter
                        </DropdownMenuItem>
                    </>
                )}
            </DropdownMenuContent>
        </DropdownMenu>
    );
}

export type MembersTableContext = {
    /** Options for the Roles column filter (see roleFilterOptions). */
    roleOptions: RoleFilterOption[];
    clubId: string;
    currentUserId?: string;
    leaveRequestsEnabled: boolean;
    /** Show emails only to admins. */
    showEmail: boolean;
    /**
     * Show the row checkboxes. Only for members who can act on a selection
     * ("Send emails", which "Manage members" and "Administrator" imply).
     */
    selectable: boolean;
};

const col = createDataTableColumnHelper<Member>();

export function membersTableColumns(ctx: MembersTableContext) {
    const selectColumn = col.display({
        id: "select",
        header: ({ table }) => (
            <Checkbox
                checked={table.getIsAllRowsSelected()}
                indeterminate={table.getIsSomeRowsSelected()}
                onCheckedChange={(checked) => table.toggleAllRowsSelected(checked === true)}
                aria-label="Select all"
            />
        ),
        cell: ({ row }) => (
            // stopPropagation so ticking a box doesn't open the member's page
            <div onClick={(e) => e.stopPropagation()}>
                <Checkbox
                    checked={row.getIsSelected()}
                    onCheckedChange={(checked) => row.toggleSelected(checked === true)}
                    aria-label={`Select ${row.original.username}`}
                />
            </div>
        ),
        enableSorting: false,
    });

    return col.columns([
        ...(ctx.selectable ? [selectColumn] : []),
        col.accessor("username", {
            header: "Username",
            filterFn: "includesString",
            enableSorting: false,
            cell: ({ row }) => {
                const member = row.original;
                const timedOut = member.timed_out_until && new Date(member.timed_out_until) > new Date();
                return (
                    <div className="flex items-center gap-2 font-medium">
                        <Avatar>
                            <AvatarImage src={member.avatar ?? undefined} />
                            <AvatarFallback>{member.username[0]?.toUpperCase()}</AvatarFallback>
                        </Avatar>
                        {member.username}
                        {timedOut && (
                            <Badge variant="outline" className="rounded-sm">
                                <HugeiconsIcon icon={Timer01Icon} />
                                <InviteCountdown
                                    expiresAt={member.timed_out_until!}
                                    className="text-xs text-muted-foreground"
                                />
                            </Badge>
                        )}
                        {member.pending_leave_request && (
                            <Badge variant="outline" className="rounded-sm">wants to leave</Badge>
                        )}
                    </div>
                );
            },
        }),
        col.accessor((member) => member.rank, {
            id: "rank",
            header: ({ column }) => <DataTableColumnHeader column={column} title="Rank" />,
            sortFn: (a, b) => compareRank(a.original.rank, b.original.rank),
            cell: ({ row }) => {
                const member = row.original;
                if (member.is_owner) {
                    return <Badge className="rounded-sm">Owner</Badge>;
                }
                // Highest-weighted role, picked by the backend (@everyone excluded).
                const role = member.top_role;
                if (!role) return <span className="text-muted-foreground text-sm">Member</span>;
                return (
                    <Badge variant="outline" className="rounded-sm flex items-center gap-1">
                        <span className="size-2 rounded-full" style={{ backgroundColor: role.color ?? undefined }} />
                        {role.name}
                    </Badge>
                );
            },
        }),
        col.accessor((member) => Date.parse(member.joined_at), {
            id: "joined_at",
            header: ({ column }) => <DataTableColumnHeader column={column} title="Member since" />,
            sortFn: (a, b) => Date.parse(a.original.joined_at) - Date.parse(b.original.joined_at),
            cell: ({ row }) => (
                <span className="text-muted-foreground text-sm">{getTimeAgo(row.original.joined_at)}</span>
            ),
        }),
        col.accessor("email", {
            header: "Email",
            enableSorting: false,
            cell: ({ row }) => (
                <span className="text-muted-foreground text-sm">
                    {ctx.showEmail ? row.original.email : "•••••••••"}
                </span>
            ),
        }),
        col.accessor("joined_method", {
            header: "Join method",
            enableSorting: false,
            cell: ({ row }) => (
                <span className="text-muted-foreground">{row.original.joined_method || "unknown"}</span>
            ),
        }),
        col.accessor((member) => assignedRoles(member).map((role) => role.name).join(", "), {
            id: "roles",
            header: ({ column }) => <RolesFilterHeader column={column} roles={ctx.roleOptions} />,
            enableSorting: false,
            // Filter value: the ticked role ids. A member matches if they hold any of them.
            filterFn: (row, _columnId, filterValue) => {
                const roleIds = filterValue as string[] | undefined;
                if (!roleIds || roleIds.length === 0) return true;
                return assignedRoles(row.original).some((role) => roleIds.includes(role.id));
            },
            cell: ({ row }) => (
                <div className="flex flex-wrap items-center gap-1">
                    {assignedRoles(row.original).map((role) => (
                        <Badge key={role.id} variant="outline" className="rounded-sm flex items-center gap-1">
                            <span className="size-2 rounded-full" style={{ backgroundColor: role.color }} />
                            {role.name}
                        </Badge>
                    ))}
                </div>
            ),
        }),
        col.display({
            id: "actions",
            header: "",
            cell: ({ row }) => {
                const member = row.original;
                if (member.is_owner || member.user_id === ctx.currentUserId) return null;
                return (
                    // Keep clicks on the menu from opening the member's page.
                    <div className="flex justify-end" onClick={(event) => event.stopPropagation()}>
                        <MemberActions
                            clubId={ctx.clubId}
                            member={member}
                            leaveRequestsEnabled={ctx.leaveRequestsEnabled}
                        />
                    </div>
                );
            },
        }),
    ]);
}
