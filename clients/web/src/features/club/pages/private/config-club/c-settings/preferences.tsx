/**
 * /config/settings/preferences/ (shown as Notifications): what the club tells
 * its admins about. Joining options live on Settings > Joining, public posts
 * on Profile, Units on Modules.
 */
import JsonDump, { dump } from "@/features/club/components/debug/json-dump";
import React from "react";
import { toast } from "design/components/ui/toast";
import { useClubConfigOutlet } from "@/features/club/context/club-layout-context";
import { useClubPreferences } from "@/features/club/hooks/admin.hooks";
import { useUpdatePreferencesMutation } from "@/features/club/mutations";
import { useUnsavedChanges } from "@/shared/hooks/use-unsaved-changes";
import SettingsSaveBar, { apiErrorMessage, useDraft } from "@/features/club/components/forms/settings-save-bar";
import type { ClubPreferences } from "@/features/club/types/admin";
import { Field, FieldGroup, FieldDescription, FieldLabel, FieldContent, FieldTitle } from "design/components/ui/field";
import { Switch } from "design/components/ui/switch";

type Flag = "notify_on_new_member" | "notify_on_new_application" | "notify_on_event_reminder";

const FLAGS: { key: Flag; label: string; help: string }[] = [
    { key: "notify_on_new_member", label: "New members", help: "Someone joins the club." },
    { key: "notify_on_new_application", label: "New applications", help: "Someone applies to join." },
    { key: "notify_on_event_reminder", label: "Event reminders", help: "Before the club's events start." },
];

const ClubPreferencesSettings = () => {
    const { club } = useClubConfigOutlet();
    const clubId = club?.id ?? "";
    const clubSlug = club?.slug ?? "";
    const prefsQuery = useClubPreferences(clubId);
    const { data: saved, isLoading } = prefsQuery;
    const update = useUpdatePreferencesMutation(clubId, clubSlug);
    const draft = useDraft<ClubPreferences>(saved);
    const guard = useUnsavedChanges({ isDirty: draft.isDirty });
    const [error, setError] = React.useState<string | null>(null);

    if (isLoading || !saved) return <><p>Loading…</p><JsonDump label="GET settings/preferences/" value={dump(prefsQuery)} /></>;

    const values = draft.values;

    const handleSave = () => {
        setError(null);
        const changes: Partial<Record<Flag, boolean>> = {};
        for (const flag of FLAGS) {
            if (flag.key in draft.changes) changes[flag.key] = Boolean(draft.changes[flag.key]);
        }
        update.mutate(changes, {
            onSuccess: () => {
                toast.add({ title: "Notifications updated", type: "success" });
                guard.proceed();
            },
            onError: (e) => setError(apiErrorMessage(e)),
        });
    };

    return (
        <>
            {/* <JsonDump label="GET settings/preferences/" value={dump(prefsQuery)} />
            <JsonDump label="PATCH settings/preferences/ (last response)" value={dump(update)} /> */}
            <div className="relative min-h-full pb-24 md:p-4 space-y-6">
                <section className="space-y-3 w-full flex flex-col gap-8">
                    {FLAGS.map((flag) => (
                        <FieldGroup key={flag.key} className="w-full border rounded-md">
                            <Field className="" orientation="horizontal">
                                <FieldLabel htmlFor={`switch-${flag.key}`} className="p-3 rounded-md">
                                    <FieldContent>
                                        <FieldTitle>{flag.label}</FieldTitle>
                                        {flag.help && <FieldDescription className="text-sm text-muted-foreground">{flag.help}</FieldDescription>}
                                    </FieldContent>
                                    <Switch
                                        id={`switch-${flag.key}`}
                                        checked={Boolean(values[flag.key])}
                                        onCheckedChange={(e) => draft.set(flag.key, e)}
                                    />{" "}
                                </FieldLabel>
                            </Field>
                        </FieldGroup>
                    ))}
                </section>

                <SettingsSaveBar
                    label="notifications"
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
        </>
    );
};

export default ClubPreferencesSettings;
