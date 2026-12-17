/** /config/settings/media/: avatar and banner (club.settings). Plain HTML for now. */
import JsonDump, { dump } from "@/features/club/components/debug/json-dump";
import { toast } from "design/components/ui/toast";
import { useClubConfigOutlet } from "@/features/club/context/club-layout-context";
import { useClubSettings } from "@/features/club/hooks/admin.hooks";
import {
    useClearClubMediaMutation,
    useUploadClubMediaMutation,
} from "@/features/club/mutations";
import { apiErrorMessage } from "@/features/club/components/forms/settings-save-bar";
import { Input } from "design/components/ui/input";
import { Button } from "design/components/ui/button";

const KINDS = ["avatar", "banner"] as const;

const ClubMediaSettings = () => {
    const { club } = useClubConfigOutlet();
    const clubId = club?.id ?? "";
    const clubSlug = club?.slug ?? "";
    const settingsQuery = useClubSettings(clubId);
    const { data: settings, isLoading } = settingsQuery;
    const upload = useUploadClubMediaMutation(clubId, clubSlug);
    const clear = useClearClubMediaMutation(clubId, clubSlug);

    if (isLoading || !settings)
        return (
            <>
                <p>Loading…</p>
                {/* <JsonDump label="GET settings/" value={dump(settingsQuery)} /> */}
            </>
        );

    const onError = (e: unknown) =>
        toast.add({ title: apiErrorMessage(e), type: "error" });

    return (
        <>
            {/* <JsonDump label="GET settings/" value={dump(settingsQuery)} />
            <JsonDump label="POST settings/media/ (last response)" value={dump(upload)} />
            <JsonDump label="DELETE settings/media/ (last response)" value={dump(clear)} /> */}
            <div className="p-4 space-y-6">
                {KINDS.map((kind) => (
                    <section key={kind} className="space-y-2">
                        <h3>{kind === "avatar" ? "Avatar" : "Banner"}</h3>
                        {settings[kind] ? (
                            <img
                                src={settings[kind]!}
                                alt={kind}
                                style={{ maxHeight: 120 }}
                            />
                        ) : (
                            <p>None</p>
                        )}
                        <Input
                            type="file"
                            accept="image/*"
                            className="cursor-pointer"
                            disabled={upload.isPending}
                            onChange={(e) => {
                                const file = e.target.files?.[0];
                                if (!file) return;
                                upload.mutate(
                                    { kind, file },
                                    {
                                        onSuccess: () =>
                                            toast.add({ title: `${kind} updated`, type: "success" }),
                                        onError,
                                    },
                                );
                                e.target.value = "";
                            }}
                        />
                        {settings[kind] && (
                            <Button
                                type="button"
                                size="lg"
                                variant="destructive"
                                disabled={clear.isPending}
                                className={'rounded-full'}
                                onClick={() =>
                                    clear.mutate(kind, {
                                        onSuccess: () =>
                                            toast.add({ title: `${kind} removed`, type: "success" }),
                                        onError,
                                    })
                                }
                            >
                                Remove {kind}
                            </Button>
                        )}
                    </section>
                ))}
            </div>
        </>
    );
};

export default ClubMediaSettings;
