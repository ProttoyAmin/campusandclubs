/**
 * Create a unit, or rename / recolour / move one. A unit can sit under
 * another one, up to `maxDepth` levels; it can't move under itself or under
 * one of its own units (the server checks too).
 */
import React from "react";
import { Button } from "design/components/ui/button";
import { Input } from "design/components/ui/input";
import { Textarea } from "design/components/ui/textarea";
import { Field, FieldDescription, FieldGroup, FieldLabel } from "design/components/ui/field";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "design/components/ui/select";
import { toast } from "design/components/ui/toast";
import ResponsiveDialog from "@/shared/components/responsive-dialog";
import { apiErrorMessage } from "@/features/club/components/forms/settings-save-bar";
import { useCreateUnitMutation, useUpdateUnitMutation } from "@/features/club/mutations";
import type { Unit, UnitWrite } from "@/features/club/types/units";

const TOP = "top";

/** Ids of `unit` and every unit under it. */
export function subtreeIds(units: readonly Unit[], unitId: number): Set<number> {
    const ids = new Set([unitId]);
    // `units` is parents-first, so one pass finds every descendant.
    for (const u of units) if (u.parent !== null && ids.has(u.parent)) ids.add(u.id);
    return ids;
}

/** How many levels `unitId`'s subtree spans (1 for a leaf). */
function subtreeHeight(units: readonly Unit[], unitId: number): number {
    const ids = subtreeIds(units, unitId);
    const top = units.find((u) => u.id === unitId)?.depth ?? 1;
    return Math.max(...units.filter((u) => ids.has(u.id)).map((u) => u.depth - top + 1), 1);
}

type Props = {
    open: boolean;
    onOpenChange: (open: boolean) => void;
    clubId: string;
    slug: string;
    unitLabel: string;
    units: Unit[];
    maxDepth: number;
    /** Edit this unit; leave out to create one. */
    unit?: Unit | null;
    /** Parent picked in advance when creating ("Add a unit under..."). */
    defaultParent?: number | null;
};

const UnitFormDialog = ({ open, onOpenChange, clubId, slug, unitLabel, units, maxDepth, unit, defaultParent }: Props) => {
    const editing = Boolean(unit);
    const [name, setName] = React.useState("");
    const [description, setDescription] = React.useState("");
    const [color, setColor] = React.useState("");
    const [parent, setParent] = React.useState<string>(TOP);
    const [error, setError] = React.useState<string | null>(null);
    const create = useCreateUnitMutation(clubId, slug);
    const update = useUpdateUnitMutation(clubId, slug);
    const pending = create.isPending || update.isPending;

    // Fill the form each time it opens.
    React.useEffect(() => {
        if (!open) return;
        setName(unit?.name ?? "");
        setDescription(unit?.description ?? "");
        setColor(unit?.color ?? "");
        const start = unit ? unit.parent : defaultParent ?? null;
        setParent(start === null || start === undefined ? TOP : String(start));
        setError(null);
    }, [open, unit, defaultParent]);

    // Where it may go: not under itself or its own units, and not too deep.
    const parentOptions = React.useMemo(() => {
        const blocked = unit ? subtreeIds(units, unit.id) : new Set<number>();
        const height = unit ? subtreeHeight(units, unit.id) : 1;
        return units.filter((u) => !blocked.has(u.id) && u.depth + height <= maxDepth);
    }, [units, unit, maxDepth]);

    const parentItems = React.useMemo(
        () => [
            { value: TOP, label: "Top level" },
            ...parentOptions.map((u) => ({ value: String(u.id), label: `${"– ".repeat(u.depth - 1)}${u.name}` })),
        ],
        [parentOptions],
    );

    const submit = (event: React.FormEvent) => {
        event.preventDefault();
        if (!name.trim()) {
            setError("Give it a name.");
            return;
        }
        if (color && !/^#[0-9a-fA-F]{6}$/.test(color)) {
            setError("Use a hex colour like #3B82F6, or leave it empty.");
            return;
        }
        setError(null);
        const data: UnitWrite = {
            name: name.trim(),
            description,
            color,
            parent: parent === TOP ? null : Number(parent),
        };
        const done = {
            onSuccess: () => {
                toast.add({ title: editing ? "Saved" : `Created ${data.name}`, type: "success" });
                onOpenChange(false);
            },
            onError: (e: unknown) => setError(apiErrorMessage(e)),
        };
        if (unit) update.mutate({ unitId: unit.id, data }, done);
        else create.mutate(data, done);
    };

    return (
        <ResponsiveDialog
            open={open}
            onOpenChange={onOpenChange}
            title={editing ? `Edit ${unit?.name}` : `New ${unitLabel.replace(/s$/, "").toLowerCase() || "unit"}`}
            description={editing ? undefined : `Add to the club's ${unitLabel.toLowerCase()}.`}
        >
            <form className="flex flex-col gap-4" onSubmit={submit}>
                <FieldGroup>
                    <Field>
                        <FieldLabel htmlFor="unit-name">Name</FieldLabel>
                        <Input
                            id="unit-name"
                            value={name}
                            maxLength={100}
                            autoFocus
                            placeholder="For example Human Resources"
                            onChange={(e) => setName(e.target.value)}
                        />
                    </Field>
                    <Field>
                        <FieldLabel htmlFor="unit-description">Description</FieldLabel>
                        <Textarea
                            id="unit-description"
                            value={description}
                            rows={3}
                            placeholder="What it does (optional)"
                            onChange={(e) => setDescription(e.target.value)}
                        />
                    </Field>
                    <Field>
                        <FieldLabel>Sits under</FieldLabel>
                        <Select items={parentItems} value={parent} onValueChange={(v) => setParent(String(v ?? TOP))}>
                            <SelectTrigger className="w-full">
                                <SelectValue />
                            </SelectTrigger>
                            <SelectContent>
                                {parentItems.map((item) => (
                                    <SelectItem key={item.value} value={item.value}>
                                        {item.label}
                                    </SelectItem>
                                ))}
                            </SelectContent>
                        </Select>
                        <FieldDescription>
                            Leads and roles of a unit also reach the units under it. Up to {maxDepth} levels.
                        </FieldDescription>
                    </Field>
                    <Field>
                        <FieldLabel htmlFor="unit-color">Colour</FieldLabel>
                        <div className="flex items-center gap-3">
                            <Input
                                id="unit-color"
                                value={color}
                                maxLength={7}
                                placeholder="#3B82F6"
                                onChange={(e) => setColor(e.target.value)}
                            />
                            <span
                                aria-hidden
                                className="size-8 shrink-0 rounded-full border"
                                style={{ backgroundColor: color || "transparent" }}
                            />
                        </div>
                    </Field>
                </FieldGroup>
                {error && <p className="text-sm text-destructive">{error}</p>}
                <div className="flex justify-end gap-2">
                    <Button type="button" variant="ghost" onClick={() => onOpenChange(false)} disabled={pending}>
                        Cancel
                    </Button>
                    <Button type="submit" disabled={pending}>
                        {editing ? "Save" : "Create"}
                    </Button>
                </div>
            </form>
        </ResponsiveDialog>
    );
};

export default UnitFormDialog;
