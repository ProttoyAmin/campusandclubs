/** /config/settings/banned-members/: active bans, with unban (members.ban). Plain HTML for now. */
import JsonDump, { dump } from "@/features/club/components/debug/json-dump";
import { toast } from "design/components/ui/toast";
import { useClubConfigOutlet } from "@/features/club/context/club-layout-context";
import { useSanctions } from "@/features/club/hooks/admin.hooks";
import { useUnbanMutation } from "@/features/club/mutations";
import { apiErrorMessage } from "@/features/club/components/forms/settings-save-bar";
import { useClubAccess } from "@/features/club/access";
import { isUnavailable, userLabel } from "@/utils/unavailable-user";

const BannedMembers = () => {
    const { club } = useClubConfigOutlet();
    const clubId = club?.id ?? "";
    const { can } = useClubAccess();
    const bansQuery = useSanctions(clubId, { type: "ban", active: true });
    const { data: data, isLoading } = bansQuery;
    const unban = useUnbanMutation(clubId);

    if (isLoading) return <><p>Loading…</p><JsonDump label="GET sanctions/?type=ban&active=true" value={dump(bansQuery)} /></>;
    const bans = data?.results ?? [];

    if (bans.length === 0) return <><p className="p-4">Nobody is banned from this club.</p><JsonDump label="GET sanctions/?type=ban&active=true" value={dump(bansQuery)} /></>;

    return (
        <>
            <JsonDump label="GET sanctions/?type=ban&active=true" value={dump(bansQuery)} />
            <JsonDump label="POST unban (last response)" value={dump(unban)} />
        <div className="p-4">
            <table className="w-full">
                <thead>
                    <tr>
                        <th align="left">User</th>
                        <th align="left">Reason</th>
                        <th align="left">Banned by</th>
                        <th align="left">Banned at</th>
                        <th />
                    </tr>
                </thead>
                <tbody>
                    {bans.map((ban) => (
                        <tr key={ban.id}>
                            <td>{userLabel(ban.user)}</td>
                            <td>{ban.reason || "—"}</td>
                            <td>{ban.issued_by ? userLabel(ban.issued_by) : "—"}</td>
                            <td>{new Date(ban.created_at).toLocaleString()}</td>
                            <td align="right">
                                {can("members.ban") && !isUnavailable(ban.user) && (
                                    <button
                                        type="button"
                                        disabled={unban.isPending}
                                        onClick={() =>
                                            unban.mutate(ban.user.username!, {
                                                onSuccess: () => toast.add({ title: `${ban.user.username} was unbanned`, type: "success" }),
                                                onError: (e) => toast.add({ title: apiErrorMessage(e), type: "error" }),
                                            })
                                        }
                                    >
                                        Unban
                                    </button>
                                )}
                            </td>
                        </tr>
                    ))}
                </tbody>
            </table>
        </div>
        </>
    );
};

export default BannedMembers;
