/** /config/settings/profile/: name, about, rules (club.settings). Plain HTML for now. */
import JsonDump, { dump } from "@/features/club/components/debug/json-dump";
import React from "react";
import { toast } from "design/components/ui/toast";
import { useClubOutlet } from "@/features/club/context/club-layout-context";
import { useClubSettings } from "@/features/club/hooks/admin.hooks";
import { useUpdateProfileMutation } from "@/features/club/mutations";
import { useUnsavedChanges } from "@/shared/hooks/use-unsaved-changes";
import SettingsSaveBar, { apiErrorMessage, useDraft } from "@/features/club/components/forms/settings-save-bar";
import { Input } from "design/components/ui/input";
import { Label } from "design/components/ui/label";
import { Textarea } from "design/components/ui/textarea";
import ClubMediaSettings from "./media";

type Profile = { name: string; about: string; rules: string };

const ClubProfileSettings = () => {
    const { club } = useClubOutlet();
    const clubId = club?.id ?? "";
    const clubSlug = club?.slug ?? "";
    const settingsQuery = useClubSettings(clubId);
    const { data: settings, isLoading } = settingsQuery;
    const update = useUpdateProfileMutation(clubId, clubSlug);
    const saved = React.useMemo<Profile | undefined>(
        () => settings && { name: settings.name, about: settings.about ?? "", rules: settings.rules ?? "" },
        [settings],
    );
    const draft = useDraft<Profile>(saved);
    const guard = useUnsavedChanges({ isDirty: draft.isDirty });
    const [error, setError] = React.useState<string | null>(null);

    if (isLoading || !saved) return <><p>Loading…</p><JsonDump label="GET settings/" value={dump(settingsQuery)} /></>;

    const handleSave = () => {
        setError(null);
        update.mutate(draft.changes, {
            onSuccess: () => {
                toast.add({ title: "Club profile updated", type: "success" });
                guard.proceed();
            },
            onError: (e) => setError(apiErrorMessage(e)),
        });
    };

    return (
        <>
            {/* <JsonDump label="GET settings/" value={dump(settingsQuery)} />
            <JsonDump label="PATCH settings/profile/ (last response)" value={dump(update)} /> */}
            <div className="relative min-h-full pb-24 p-4 space-y-4">
                <div className="space-y-2">
                    <Label htmlFor="club-name">Name</Label>
                    <Input id="club-name" value={draft.values.name} onChange={(e) => draft.set("name", e.target.value)} />
                </div>
                <div className="space-y-2">
                    <Label htmlFor="club-about">About</Label>
                    <Textarea id="club-about" rows={4} value={draft.values.about} onChange={(e) => draft.set("about", e.target.value)} />
                </div>
                <div className="space-y-2">
                    <Label htmlFor="club-rules">Rules</Label>
                    <Textarea id="club-rules" rows={6} value={draft.values.rules} onChange={(e) => draft.set("rules", e.target.value)} />
                </div>
                <ClubMediaSettings />
                {/* TODO: category picker (PATCH accepts `category` as an id). */}

                <SettingsSaveBar
                    label="the club profile"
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

export default ClubProfileSettings;
