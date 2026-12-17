/**
 * /clubs/:slug/config/units/: the club's units (departments, teams...) as a
 * tree. Every member sees them; units.manage adds, edits, moves and archives
 * them. Open a unit for its lead, members and unit roles.
 *
 * The section only exists while the Units module is on (access/sections.ts).
 */
import React from "react";
import { Button } from "design/components/ui/button";
import { Skeleton } from "design/components/ui/skeleton";
import { toast } from "design/components/ui/toast";
import EmptyState from "@/shared/components/empty-state";
import ResponsiveDialog from "@/shared/components/responsive-dialog";
import AppAlertDialog from "@/shared/components/alert";
import { useClubConfigOutlet } from "@/features/club/context/club-layout-context";
import { useClubAccess } from "@/features/club/access";
import { apiErrorMessage } from "@/features/club/components/forms/settings-save-bar";
import { useClubUnits } from "@/features/club/hooks/units.hooks";
import { useArchiveUnitMutation } from "@/features/club/mutations";
import UnitFormDialog, { subtreeIds } from "@/features/club/components/units/unit-form-dialog";
import UnitPanel from "@/features/club/components/units/unit-panel";
import type { Unit } from "@/features/club/types/units";

type FormState = { open: boolean; unit: Unit | null; parent: number | null };

const UnitsPage = () => {
    const { club } = useClubConfigOutlet();
    const clubId = club?.id ?? "";
    const slug = club?.slug ?? "";
    const access = useClubAccess();
    const canManage = access.can("units.manage");

    const { data, isPending, isError, error, refetch, isFetching } = useClubUnits(clubId);
    const [openId, setOpenId] = React.useState<number | null>(null);
    const [form, setForm] = React.useState<FormState>({ open: false, unit: null, parent: null });
    const [archiving, setArchiving] = React.useState<Unit | null>(null);
    const archive = useArchiveUnitMutation(clubId, slug);

    const units = React.useMemo(() => data?.units ?? [], [data]);
    const label = data?.unit_label || "Units";
    const maxDepth = data?.max_depth ?? 3;
    const openUnit = units.find((u) => u.id === openId) ?? null;

    if (!club) return null;

    const newUnit = (parent: number | null = null) => setForm({ open: true, unit: null, parent });

    let body: React.ReactNode;
    if (isPending) {
        body = (
            <div className="flex flex-col gap-2">
                {Array.from({ length: 4 }, (_, i) => <Skeleton key={i} className="h-14" />)}
            </div>
        );
    } else if (isError) {
        body = (
            <div className="flex flex-col items-center gap-2 py-10 text-sm">
                <p className="text-destructive">{error?.message ?? `Couldn't load ${label.toLowerCase()}.`}</p>
                <Button variant="outline" size="sm" onClick={() => refetch()} disabled={isFetching}>
                    Try again
                </Button>
            </div>
        );
    } else if (units.length === 0) {
        body = (
            <EmptyState
                title={`No ${label.toLowerCase()} yet`}
                description={
                    canManage
                        ? `Create the first one to group members, give them a lead and roles of their own.`
                        : `The club hasn't set up any ${label.toLowerCase()}.`
                }
            />
        );
    } else {
        body = (
            <ul className="flex flex-col divide-y rounded-md border">
                {units.map((unit) => {
                    const extra = unit.my_permissions.length > 0;
                    return (
                        <li key={unit.id}>
                            <div
                                className="flex items-center gap-3 p-3"
                                style={{ paddingLeft: `${0.75 + (unit.depth - 1) * 1.5}rem` }}
                            >
                                <span
                                    aria-hidden
                                    className="size-3 shrink-0 rounded-full border"
                                    style={{ backgroundColor: unit.color || "transparent" }}
                                />
                                <button
                                    type="button"
                                    className="flex min-w-0 flex-1 flex-col items-start text-left"
                                    onClick={() => setOpenId(unit.id)}
                                >
                                    <span className="truncate text-sm font-medium hover:underline">{unit.name}</span>
                                    <span className="text-xs text-muted-foreground">
                                        {unit.member_count} {unit.member_count === 1 ? "member" : "members"}
                                        {unit.lead ? ` · Lead: ${unit.lead.username}` : " · No lead"}
                                        {extra ? " · You can manage this" : ""}
                                    </span>
                                </button>
                                {canManage && (
                                    <div className="flex shrink-0 items-center gap-1">
                                        {unit.depth < maxDepth && (
                                            <Button size="xs" variant="ghost" onClick={() => newUnit(unit.id)}>
                                                Add under
                                            </Button>
                                        )}
                                        <Button
                                            size="xs"
                                            variant="ghost"
                                            onClick={() => setForm({ open: true, unit, parent: unit.parent })}
                                        >
                                            Edit
                                        </Button>
                                        <Button size="xs" variant="ghost" onClick={() => setArchiving(unit)}>
                                            Archive
                                        </Button>
                                    </div>
                                )}
                            </div>
                        </li>
                    );
                })}
            </ul>
        );
    }

    const archivingCount = archiving ? subtreeIds(units, archiving.id).size : 0;

    return (
        <div className="flex flex-col gap-4 md:p-4">
            <div className="flex items-start justify-between gap-3">
                <p className="text-sm text-muted-foreground">
                    {label} group members inside the club. A lead and unit roles only count inside their unit and
                    the units under it.
                </p>
                {canManage && <Button onClick={() => newUnit()}>New</Button>}
            </div>

            {body}

            <ResponsiveDialog
                open={openUnit !== null}
                onOpenChange={(open) => !open && setOpenId(null)}
                title={openUnit?.name ?? ""}
                size="lg"
            >
                {openUnit && <UnitPanel clubId={clubId} slug={slug} unit={openUnit} />}
            </ResponsiveDialog>

            <UnitFormDialog
                open={form.open}
                onOpenChange={(open) => setForm((f) => ({ ...f, open }))}
                clubId={clubId}
                slug={slug}
                unitLabel={label}
                units={units}
                maxDepth={maxDepth}
                unit={form.unit}
                defaultParent={form.parent}
            />

            <AppAlertDialog
                open={archiving !== null}
                onOpenChange={(open) => !open && setArchiving(null)}
                title={`Archive ${archiving?.name ?? ""}?`}
                description={
                    archivingCount > 1
                        ? `This also archives the ${archivingCount - 1} unit(s) under it. Members and history stay, but the lead and unit roles stop granting anything.`
                        : "Members and history stay, but the lead and unit roles stop granting anything."
                }
                cancelText="Cancel"
                confirmText="Archive"
                variant="destructive"
                onCancel={() => setArchiving(null)}
                onConfirm={() => {
                    if (!archiving) return;
                    const target = archiving;
                    archive.mutate(target.id, {
                        onSuccess: () => {
                            toast.add({ title: `Archived ${target.name}`, type: "success" });
                            if (openId !== null && subtreeIds(units, target.id).has(openId)) setOpenId(null);
                        },
                        onError: (e) =>
                            toast.add({ title: "Couldn't archive it", description: apiErrorMessage(e), type: "error" }),
                    });
                    setArchiving(null);
                }}
            />
        </div>
    );
};

export default UnitsPage;
