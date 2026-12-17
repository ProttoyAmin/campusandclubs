/**
 * Approve the ticked applications, optionally placing the new members in
 * units. The unit pick is optional and only shown while the club has Units
 * on; it lists the units the reviewer may add people to (units.assign, or
 * members.manage inside the unit).
 */
import React from "react";
import ResponsiveDialog from "@/shared/components/responsive-dialog";
import { Button } from "design/components/ui/button";
import { Checkbox } from "design/components/ui/checkbox";
import { Label } from "design/components/ui/label";
import { useClubAccess } from "@/features/club/access";
import { useClubUnits } from "@/features/club/hooks/units.hooks";

type Props = {
    open: boolean;
    onOpenChange: (open: boolean) => void;
    clubId: string;
    unitsOn: boolean;
    count: number;
    /** Selected ones still pending while the club interviews: they'll be skipped. */
    needInterview: number;
    busy?: boolean;
    onConfirm: (unitIds: number[]) => void;
};

const ApproveApplicationsDialog = ({ open, onOpenChange, clubId, unitsOn, count, needInterview, busy, onConfirm }: Props) => {
    const { can, canIn } = useClubAccess();
    const { data } = useClubUnits(clubId, { enabled: open && unitsOn });
    const [picked, setPicked] = React.useState<number[]>([]);

    React.useEffect(() => {
        if (!open) setPicked([]);
    }, [open]);

    const units = (data?.units ?? []).filter((u) => can("units.assign") || canIn("members.manage", u.id));
    const label = data?.unit_label ?? "Units";
    const toggle = (id: number, on: boolean) =>
        setPicked((prev) => (on ? [...prev, id] : prev.filter((x) => x !== id)));

    return (
        <ResponsiveDialog
            open={open}
            onOpenChange={onOpenChange}
            title={`Approve ${count} application${count === 1 ? "" : "s"}`}
            description="They become members right away and get an email."
            footer={
                <div className="flex w-full justify-end gap-2">
                    <Button variant="ghost" onClick={() => onOpenChange(false)} disabled={busy}>
                        Cancel
                    </Button>
                    <Button onClick={() => onConfirm(picked)} disabled={busy}>
                        {busy ? "Approving…" : "Approve"}
                    </Button>
                </div>
            }
        >
            <div className="space-y-4">
                {needInterview > 0 && (
                    <p role="alert" className="text-sm text-muted-foreground">
                        {needInterview} of them {needInterview === 1 ? "hasn't" : "haven't"} had an interview yet
                        and will be skipped. Move them to interview first.
                    </p>
                )}
                {unitsOn && units.length > 0 && (
                    <div className="space-y-2">
                        <p className="text-sm font-medium">Add them to {label.toLowerCase()} (optional)</p>
                        <div className="max-h-64 space-y-1 overflow-y-auto">
                            {units.map((unit) => (
                                <Label key={unit.id} className="flex items-center gap-2 rounded-md p-2 hover:bg-muted">
                                    <Checkbox
                                        checked={picked.includes(unit.id)}
                                        onCheckedChange={(on) => toggle(unit.id, on === true)}
                                    />
                                    <span style={{ paddingLeft: `${(unit.depth - 1) * 12}px` }}>{unit.name}</span>
                                </Label>
                            ))}
                        </div>
                    </div>
                )}
            </div>
        </ResponsiveDialog>
    );
};

export default ApproveApplicationsDialog;
