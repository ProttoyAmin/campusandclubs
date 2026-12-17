/**
 * /config/settings/modules/: features you add to the club (only Units for
 * now) and what the club calls its units. Same layout as Notifications.
 *
 * Applications, interviews and leave requests aren't switched here: they
 * follow Settings > Joining (access, interviews, leaving).
 *
 * Turning a module off deletes nothing: its pages hide, its endpoints refuse
 * and its permissions grant nothing, so turning it back on restores it all.
 */
import React from "react";
import { Link } from "react-router-dom";
import { toast } from "design/components/ui/toast";
import { useClubConfigOutlet } from "@/features/club/context/club-layout-context";
import { useClubModules } from "@/features/club/hooks/admin.hooks";
import { useUpdateModulesMutation } from "@/features/club/mutations";
import { useUnsavedChanges } from "@/shared/hooks/use-unsaved-changes";
import SettingsSaveBar, { apiErrorMessage, useDraft } from "@/features/club/components/forms/settings-save-bar";
import type { ClubModulesUpdate } from "@/features/club/types/admin";
import { Field, FieldGroup, FieldDescription, FieldLabel, FieldContent, FieldTitle } from "design/components/ui/field";
import { Switch } from "design/components/ui/switch";
import { Input } from "design/components/ui/input";
import { paths } from "@/settings/routes";

type Draft = { units: boolean; unit_label: string };

const ClubModulesSettings = () => {
    const { club } = useClubConfigOutlet();
    const clubId = club?.id ?? "";
    const clubSlug = club?.slug ?? "";
    const { data, isLoading } = useClubModules(clubId);
    const update = useUpdateModulesMutation(clubId, clubSlug);

    const saved = React.useMemo<Draft | undefined>(
        () => (data ? { units: data.modules.units, unit_label: data.unit_label } : undefined),
        [data],
    );
    const draft = useDraft<Draft>(saved);
    const guard = useUnsavedChanges({ isDirty: draft.isDirty });
    const [error, setError] = React.useState<string | null>(null);

    if (isLoading || !data || !saved) return <p>Loading…</p>;

    const values = draft.values;

    const handleSave = () => {
        setError(null);
        const { unit_label, units } = draft.changes;
        const payload: ClubModulesUpdate = {};
        if (units !== undefined) payload.modules = { units };
        if (unit_label !== undefined) payload.unit_label = unit_label;
        update.mutate(payload, {
            onSuccess: () => {
                toast.add({ title: "Modules updated", type: "success" });
                guard.proceed();
            },
            onError: (e) => setError(apiErrorMessage(e)),
        });
    };

    return (
        <div className="relative min-h-full pb-24 md:p-4 space-y-6">
            <p className="text-sm text-muted-foreground">
                Turning a module off hides it and keeps its data, so turning it back on restores
                everything. Applications, interviews and leave requests follow{" "}
                <Link className="underline" to={paths.private.club.settings.joining(clubSlug)}>Joining</Link>.
            </p>

            <section className="space-y-3 w-full flex flex-col gap-8">
                <FieldGroup className="w-full border rounded-md">
                    <Field orientation="horizontal">
                        <FieldLabel htmlFor="module-units" className="p-3 rounded-md">
                            <FieldContent>
                                <FieldTitle>Units</FieldTitle>
                                <FieldDescription className="text-sm text-muted-foreground">
                                    Groups inside the club, such as departments or teams, with their own roles and leads.
                                </FieldDescription>
                            </FieldContent>
                            <Switch
                                id="module-units"
                                checked={values.units}
                                onCheckedChange={(on) => draft.set("units", on)}
                            />
                        </FieldLabel>
                    </Field>
                </FieldGroup>

                {values.units && (
                    <FieldGroup className="w-full border rounded-md p-3">
                        <Field>
                            <FieldLabel htmlFor="unit-label">What the club calls its units</FieldLabel>
                            <Input
                                id="unit-label"
                                value={values.unit_label}
                                maxLength={32}
                                placeholder="Departments"
                                onChange={(e) => draft.set("unit_label", e.target.value)}
                            />
                            <FieldDescription className="text-sm text-muted-foreground">
                                For example Departments, Teams or Committees.
                            </FieldDescription>
                        </Field>
                    </FieldGroup>
                )}
            </section>

            <SettingsSaveBar
                label="modules"
                isDirty={draft.isDirty}
                isPending={update.isPending}
                error={error}
                guard={guard}
                onSave={handleSave}
                onDiscard={() => {
                    draft.discard();
                    setError(null);
                    guard.proceed();
                }}
            />
        </div>
    );
};

export default ClubModulesSettings;
