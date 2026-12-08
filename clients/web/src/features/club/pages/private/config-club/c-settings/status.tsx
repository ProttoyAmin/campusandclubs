/** /config/settings/status/: the owner pauses or reactivates the club. Plain HTML for now. */
import JsonDump, { dump } from "@/features/club/components/debug/json-dump";
import { toast } from "design/components/ui/toast";
import { useClubOutlet } from "@/features/club/context/club-layout-context";
import { useClubSettings } from "@/features/club/hooks/admin.hooks";
import { useUpdateStatusMutation } from "@/features/club/mutations";
import { apiErrorMessage } from "@/features/club/components/forms/settings-save-bar";

const ClubStatusSettings = () => {
    const { club } = useClubOutlet();
    const clubId = club?.id ?? "";
    const clubSlug = club?.slug ?? "";
    const settingsQuery = useClubSettings(clubId);
    const { data: settings, isLoading } = settingsQuery;
    const update = useUpdateStatusMutation(clubId, clubSlug);

    if (isLoading || !settings) return <><p>Loading…</p><JsonDump label="GET settings/" value={dump(settingsQuery)} /></>;

    const change = (status: "active" | "paused") =>
        update.mutate(status, {
            onSuccess: () =>
                toast.add({ title: status === "paused" ? "Club paused" : "Club is active again", type: "success" }),
            onError: (e) => toast.add({ title: apiErrorMessage(e), type: "error" }),
        });

    return (
        <>
            <JsonDump label="GET settings/" value={dump(settingsQuery)} />
            <JsonDump label="PATCH settings/status/ (last response)" value={dump(update)} />
        <div className="p-4 space-y-4">
            <p>
                Status: <strong>{settings.status}</strong>
                {settings.paused_at && <> (paused since {new Date(settings.paused_at).toLocaleString()})</>}
            </p>
            <p className="text-sm text-muted-foreground">
                A paused club takes no new members or applications. Archived and suspended are set by the platform.
            </p>
            {!settings.can_change_status ? (
                <p>Only the club owner can pause or reactivate the club.</p>
            ) : settings.status === "active" ? (
                <button type="button" disabled={update.isPending} onClick={() => change("paused")}>
                    Pause club
                </button>
            ) : settings.status === "paused" ? (
                <button type="button" disabled={update.isPending} onClick={() => change("active")}>
                    Reactivate club
                </button>
            ) : (
                <p>This club is {settings.status}. Contact support to change it.</p>
            )}
        </div>
        </>
    );
};

export default ClubStatusSettings;
