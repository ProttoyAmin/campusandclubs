/**
 * /config/settings/preferences/: every ClubPreference flag on one page.
 * Plain HTML for now; the UI comes later.
 */
import JsonDump, { dump } from "@/features/club/components/debug/json-dump";
import React from "react";
import { toast } from "design/components/ui/toast";
import { useClubOutlet } from "@/features/club/context/club-layout-context";
import { useClubPreferences } from "@/features/club/hooks/admin.hooks";
import { useUpdatePreferencesMutation } from "@/features/club/mutations";
import { useUnsavedChanges } from "@/shared/hooks/use-unsaved-changes";
import SettingsSaveBar, { apiErrorMessage, useDraft } from "@/features/club/components/forms/settings-save-bar";
import type { ClubPreferences } from "@/features/club/types/admin";
import { Field, FieldGroup, FieldDescription, FieldLabel, FieldContent, FieldTitle } from "design/components/ui/field";
import { Switch } from "design/components/ui/switch";
import { Select, SelectContent, SelectGroup, SelectItem, SelectLabel, SelectTrigger, SelectValue } from "design/components/ui/select";
import { Label } from "design/components/ui/label";

type Flag = Exclude<
    keyof ClubPreferences,
    "id" | "club" | "application_decision" | "skips_interview" | "created_at" | "updated_at"
>;

const FLAGS: { key: Flag; label: string; help: string }[] = [
    { key: "requires_interview", label: "Require an interview", help: "Approving an application moves it to “interview scheduled”; approving again admits the member." },
    { key: "allow_reapplication", label: "Allow re-applying", help: "People whose application was rejected may apply again." },
    { key: "leave_application", label: "Members must request to leave", help: "Leaving files a leave request that someone with “Review leave requests” approves." },
    { key: "allow_public_posts", label: "Allow public posts", help: "Club posts can be shown outside the club." },
    { key: "notify_on_new_member", label: "Notify on new member", help: "" },
    { key: "notify_on_new_application", label: "Notify on new application", help: "" },
    { key: "notify_on_event_reminder", label: "Event reminders", help: "" },
];

const ClubPreferencesSettings = () => {
    const { club } = useClubOutlet();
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
    const skipsInterview = values.application_decision === "auto_accept" && values.requires_interview;

    const handleSave = () => {
        setError(null);
        update.mutate(draft.changes, {
            onSuccess: () => {
                toast.add({ title: "Preferences updated", type: "success" });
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
                <section className="w-full">
                    {/* <h3>Applications</h3> */}
                    <Label className="w-full">
                        Decision{" "}
                        <Select items={values} onValueChange={(value) => draft.set("application_decision", value as ClubPreferences["application_decision"])}>
                            <SelectTrigger className="w-full max-w-48">
                                <SelectValue placeholder={values.application_decision} />
                            </SelectTrigger>
                            <SelectContent>
                                <SelectGroup>
                                    <SelectItem value={"manual"}>Manual review</SelectItem>
                                    <SelectItem value={"auto_accept"}>Auto accept</SelectItem>
                                </SelectGroup>
                            </SelectContent>
                        </Select>
                    </Label>
                    {skipsInterview && (
                        <p role="alert" className="text-sm text-muted-foreground">
                            Auto accept is on, so applicants are admitted right away and skip the interview.
                        </p>
                    )}
                </section>

                <section className="space-y-3 w-full flex flex-col gap-8">
                    {FLAGS.map((flag) => (
                        <FieldGroup className="w-full border rounded-md">
                            <Field key={flag.key} className="" orientation="horizontal">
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
                    label="preferences"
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
