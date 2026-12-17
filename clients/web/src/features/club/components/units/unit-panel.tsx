/**
 * One unit: its lead, its members and the unit roles they hold here.
 * Every control shows only to those who may use it; the server checks again.
 *
 *   change the lead        units.manage or units.assign
 *   add / remove members   units.assign, or members.manage in this unit (a lead)
 *   give / take roles      roles.assign or units.assign, or roles.assign here
 *   email the unit         emails.send, club-wide or here
 */
import React from "react";
import { HugeiconsIcon } from "@hugeicons/react";
import { Cancel01Icon } from "@hugeicons/core-free-icons";
import { Avatar, AvatarFallback, AvatarImage } from "design/components/ui/avatar";
import { Badge } from "design/components/ui/badge";
import { Button } from "design/components/ui/button";
import { Skeleton } from "design/components/ui/skeleton";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "design/components/ui/select";
import { toast } from "design/components/ui/toast";
import { useClubAccess } from "@/features/club/access";
import { apiErrorMessage } from "@/features/club/components/forms/settings-save-bar";
import MembersSearchInput from "@/features/club/components/club/member-search-input";
import { useClubRoleList, useUnitMembers } from "@/features/club/hooks/units.hooks";
import {
    useAddUnitMembersMutation,
    useAssignUnitRoleMutation,
    useRemoveUnitMemberMutation,
    useSetUnitLeadMutation,
    useUnassignUnitRoleMutation,
} from "@/features/club/mutations";
import type { Member } from "@/features/club/http/membership.http";
import SendMemberEmailDialog from "@/features/club/components/club/send-member-email-dialog";
import type { Unit, UnitMemberRow } from "@/features/club/types/units";

const NO_LEAD = "none";

const fail = (title: string) => (e: unknown) => toast.add({ title, description: apiErrorMessage(e), type: "error" });

type Props = { clubId: string; slug: string; unit: Unit };

const UnitPanel = ({ clubId, slug, unit }: Props) => {
    const access = useClubAccess();
    const canLead = access.can("units.manage") || access.can("units.assign");
    const canMembers = access.can("units.assign") || access.canIn("members.manage", unit.id);
    const canRoles = access.can("roles.assign") || access.can("units.assign") || access.canIn("roles.assign", unit.id);
    const canEmail = access.canIn("emails.send", unit.id);
    const [emailOpen, setEmailOpen] = React.useState(false);

    const { data: rows, isPending, isError, error, refetch } = useUnitMembers(clubId, unit.id);
    const { data: roleList } = useClubRoleList(clubId, slug);
    // Roles that can be given inside a unit; the lead role goes through the lead picker.
    const unitRoles = React.useMemo(
        () => (roleList?.roles ?? []).filter((r) => (r.scope === "unit" || r.scope === "any") && !r.is_unit_lead),
        [roleList],
    );

    const [picked, setPicked] = React.useState<Member[]>([]);
    const add = useAddUnitMembersMutation(clubId, slug);
    const remove = useRemoveUnitMemberMutation(clubId, slug);
    const setLead = useSetUnitLeadMutation(clubId, slug);
    const assign = useAssignUnitRoleMutation(clubId, slug);
    const unassign = useUnassignUnitRoleMutation(clubId, slug);

    const inUnit = React.useMemo(() => new Set((rows ?? []).map((r) => r.membership.user_id)), [rows]);
    const newPicks = picked.filter((m) => !inUnit.has(m.user_id));

    const addPicked = () => {
        if (!newPicks.length) return;
        add.mutate(
            { unitId: unit.id, userIds: newPicks.map((m) => m.user_id) },
            {
                onSuccess: (r) => {
                    toast.add({ title: `Added ${r.added.length} to ${unit.name}`, type: "success" });
                    setPicked([]);
                },
                onError: fail("Couldn't add them"),
            },
        );
    };

    const leadItems = [
        { value: NO_LEAD, label: "No lead" },
        ...(rows ?? []).map((r) => ({ value: r.membership.user_id, label: r.membership.username })),
    ];

    return (
        <div className="flex flex-col gap-6">
            {unit.description && <p className="text-sm text-muted-foreground">{unit.description}</p>}

            <section className="flex flex-col gap-2">
                <h3 className="text-sm font-semibold">Lead</h3>
                {canLead ? (
                    <Select
                        items={leadItems}
                        value={unit.lead?.user_id ?? NO_LEAD}
                        disabled={setLead.isPending || isPending}
                        onValueChange={(value) => {
                            const userId = !value || value === NO_LEAD ? null : String(value);
                            setLead.mutate(
                                { unitId: unit.id, userId },
                                {
                                    onSuccess: () =>
                                        toast.add({ title: userId ? "Lead updated" : "Lead cleared", type: "success" }),
                                    onError: fail("Couldn't change the lead"),
                                },
                            );
                        }}
                    >
                        <SelectTrigger className="w-full md:w-72">
                            <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                            {leadItems.map((item) => (
                                <SelectItem key={item.value} value={item.value}>
                                    {item.label}
                                </SelectItem>
                            ))}
                        </SelectContent>
                    </Select>
                ) : (
                    <p className="text-sm">{unit.lead?.username ?? "No lead yet"}</p>
                )}
                <p className="text-xs text-muted-foreground">
                    The lead can manage posts, events, emails, members and roles in this unit and the units under it.
                    Pick someone who is already in it.
                </p>
            </section>

            {canMembers && (
                <section className="flex flex-col gap-2">
                    <h3 className="text-sm font-semibold">Add members</h3>
                    <MembersSearchInput clubId={clubId} value={picked} onValueChange={setPicked} />
                    <div className="flex justify-end">
                        <Button size="sm" onClick={addPicked} disabled={!newPicks.length || add.isPending}>
                            Add {newPicks.length || ""}
                        </Button>
                    </div>
                </section>
            )}

            <section className="flex flex-col gap-2">
                <div className="flex items-center justify-between gap-2">
                    <h3 className="text-sm font-semibold">Members {rows ? `(${rows.length})` : ""}</h3>
                    {canEmail && (rows?.length ?? 0) > 0 && (
                        <Button size="sm" variant="outline" onClick={() => setEmailOpen(true)}>
                            Email members
                        </Button>
                    )}
                </div>
                {isPending ? (
                    <div className="flex flex-col gap-2">
                        {Array.from({ length: 3 }, (_, i) => <Skeleton key={i} className="h-12" />)}
                    </div>
                ) : isError ? (
                    <div className="flex items-center gap-2 text-sm">
                        <span className="text-destructive">{error?.message ?? "Couldn't load members."}</span>
                        <Button size="sm" variant="outline" onClick={() => refetch()}>Retry</Button>
                    </div>
                ) : rows.length === 0 ? (
                    <p className="text-sm text-muted-foreground">No one is in {unit.name} yet.</p>
                ) : (
                    <ul className="flex flex-col divide-y rounded-md border">
                        {rows.map((row) => (
                            <MemberRow
                                key={row.membership.id}
                                row={row}
                                unitRoles={unitRoles}
                                canRemove={canMembers}
                                canRoles={canRoles}
                                busy={remove.isPending || assign.isPending || unassign.isPending}
                                onRemove={() =>
                                    remove.mutate(
                                        { unitId: unit.id, userId: row.membership.user_id },
                                        {
                                            onSuccess: () =>
                                                toast.add({ title: `Removed ${row.membership.username}`, type: "success" }),
                                            onError: fail("Couldn't remove them"),
                                        },
                                    )
                                }
                                onGive={(roleId) =>
                                    assign.mutate(
                                        { unitId: unit.id, roleId, userIds: [row.membership.user_id] },
                                        { onError: fail("Couldn't give the role") },
                                    )
                                }
                                onTake={(roleId) =>
                                    unassign.mutate(
                                        { unitId: unit.id, roleId, userIds: [row.membership.user_id] },
                                        { onError: fail("Couldn't take the role away") },
                                    )
                                }
                            />
                        ))}
                    </ul>
                )}
            </section>
            {canEmail && (
                <SendMemberEmailDialog
                    open={emailOpen}
                    onOpenChange={setEmailOpen}
                    clubSlug={slug}
                    unitIds={[unit.id]}
                    members={(rows ?? []).map((r) => ({ id: r.membership.id, username: r.membership.username }))}
                />
            )}
        </div>
    );
};

type RoleOption = { id: string | number; name: string; color: string };

const MemberRow = ({
    row,
    unitRoles,
    canRemove,
    canRoles,
    busy,
    onRemove,
    onGive,
    onTake,
}: {
    row: UnitMemberRow;
    unitRoles: RoleOption[];
    canRemove: boolean;
    canRoles: boolean;
    busy: boolean;
    onRemove: () => void;
    onGive: (roleId: string | number) => void;
    onTake: (roleId: string | number) => void;
}) => {
    const held = new Set(row.roles.map((r) => String(r.id)));
    const options = unitRoles.filter((r) => !held.has(String(r.id)));
    const person = row.membership;
    return (
        <li className="flex flex-col gap-2 p-3 md:flex-row md:items-center">
            <div className="flex min-w-0 flex-1 items-center gap-2">
                <Avatar size="sm">
                    <AvatarImage src={person.user?.avatar ?? undefined} />
                    <AvatarFallback>{person.username[0]?.toUpperCase()}</AvatarFallback>
                </Avatar>
                <span className="truncate text-sm font-medium">{person.username}</span>
                {row.is_lead && <Badge variant="secondary">Lead</Badge>}
            </div>
            <div className="flex flex-wrap items-center gap-1.5">
                {row.roles
                    .filter((r) => !r.is_unit_lead)
                    .map((r) => (
                        <span
                            key={r.id}
                            className="inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs"
                        >
                            <span className="size-2 rounded-full" style={{ backgroundColor: r.color || "#99AAB5" }} />
                            {r.name}
                            {canRoles && (
                                <button
                                    type="button"
                                    aria-label={`Take ${r.name} away`}
                                    disabled={busy}
                                    onClick={() => onTake(r.id)}
                                    className="text-muted-foreground hover:text-foreground"
                                >
                                    <HugeiconsIcon icon={Cancel01Icon} size={12} />
                                </button>
                            )}
                        </span>
                    ))}
                {canRoles && options.length > 0 && (
                    <Select
                        items={options.map((r) => ({ value: String(r.id), label: r.name }))}
                        value={null}
                        disabled={busy}
                        onValueChange={(value) => value && onGive(String(value))}
                    >
                        <SelectTrigger size="sm" className="h-7 text-xs">
                            <SelectValue placeholder="Give role" />
                        </SelectTrigger>
                        <SelectContent>
                            {options.map((r) => (
                                <SelectItem key={r.id} value={String(r.id)}>
                                    {r.name}
                                </SelectItem>
                            ))}
                        </SelectContent>
                    </Select>
                )}
                {canRemove && (
                    <Button size="xs" variant="ghost" disabled={busy} onClick={onRemove}>
                        Remove
                    </Button>
                )}
            </div>
        </li>
    );
};

export default UnitPanel;
