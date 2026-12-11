/**
 * Row actions for one member on the config Members page: kick, timeout (or
 * lift it), ban, and reviewing their leave request. Each item shows only
 * with the matching permission; the backend still checks rank and answers
 * with an error that is shown as a toast.
 */
import React from "react";
import { HugeiconsIcon } from "@hugeicons/react";
import { BanIcon, ClockPlusIcon, MoreVerticalIcon, TimerOffIcon, WorkoutKickingIcon } from "@hugeicons/core-free-icons";
import { Button } from "design/components/ui/button";
import {
    DropdownMenu,
    DropdownMenuContent,
    DropdownMenuGroup,
    DropdownMenuItem,
    DropdownMenuSeparator,
    DropdownMenuTrigger,
} from "design/components/ui/dropdown-menu";
import { toast } from "design/components/ui/toast";
import ResponsiveDialog from "@/shared/components/responsive-dialog";
import { useClubAccess } from "@/features/club/access";
import {
    useApproveLeaveMutation,
    useBanMemberMutation,
    useKickMemberMutation,
    useLiftTimeoutMutation,
    useRejectLeaveMutation,
    useTimeoutMemberMutation,
} from "@/features/club/mutations";
import { apiErrorMessage } from "@/features/club/components/forms/settings-save-bar";
import type { Member } from "@/features/club/http/membership.http";

type Dialog = "kick" | "ban" | "timeout" | "leave" | null;

/** Timeout lengths offered in the dialog, in minutes (max 28 days). */
export const TIMEOUTS: { label: string; minutes: number }[] = [
    { label: "10 minutes", minutes: 10 },
    { label: "1 hour", minutes: 60 },
    { label: "1 day", minutes: 60 * 24 },
    { label: "1 week", minutes: 60 * 24 * 7 },
    { label: "28 days", minutes: 60 * 24 * 28 },
];

type MemberActionsProps = {
    clubId: string;
    member: Member;
    /** The club has `leave_application` on. */
    leaveRequestsEnabled: boolean;
};

const MemberActions = ({ clubId, member, leaveRequestsEnabled }: MemberActionsProps) => {
    const { can } = useClubAccess();
    const [dialog, setDialog] = React.useState<Dialog>(null);
    const [reason, setReason] = React.useState("");
    const [minutes, setMinutes] = React.useState(TIMEOUTS[1].minutes);

    const kick = useKickMemberMutation(clubId);
    const ban = useBanMemberMutation(clubId);
    const timeout = useTimeoutMemberMutation(clubId);
    const liftTimeout = useLiftTimeoutMutation(clubId);
    const approveLeave = useApproveLeaveMutation(clubId);
    const rejectLeave = useRejectLeaveMutation(clubId);

    const canKick = can("members.kick");
    const canBan = can("members.ban");
    const canReviewLeave = leaveRequestsEnabled && can("leaves.review") && Boolean(member.pending_leave_request);
    const isTimedOut = Boolean(member.timed_out_until && new Date(member.timed_out_until) > new Date());

    if (!canKick && !canBan && !canReviewLeave) return null;

    const open = (next: Dialog) => {
        setReason("");
        setDialog(next);
    };
    const close = () => setDialog(null);
    const feedback = (title: string) => ({
        onSuccess: () => {
            toast.add({ title, type: "success" });
            close();
        },
        onError: (e: unknown) => toast.add({ title: apiErrorMessage(e), type: "error" }),
    });
    const busy =
        kick.isPending || ban.isPending || timeout.isPending || liftTimeout.isPending ||
        approveLeave.isPending || rejectLeave.isPending;
    const username = member.username;

    return (
        <div onClick={(e) => e.stopPropagation()}>
            <DropdownMenu>
                <DropdownMenuTrigger>
                    <Button size="icon-lg" className={"p-0 m-0"} variant="ghost">
                        <HugeiconsIcon icon={MoreVerticalIcon} />
                    </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end" className={"w-52"}>
                    <DropdownMenuGroup>
                        {canReviewLeave && (
                            <>
                                <DropdownMenuItem onClick={() => open("leave")}>Review leave request</DropdownMenuItem>
                                <DropdownMenuSeparator />
                            </>
                        )}
                        {canKick &&
                            (isTimedOut ? (
                                <DropdownMenuItem
                                    disabled={busy}
                                    onClick={() => liftTimeout.mutate(username, feedback(`${username}'s timeout was lifted`))}
                                >
                                    <HugeiconsIcon icon={TimerOffIcon} />
                                    Lift timeout
                                </DropdownMenuItem>
                            ) : (
                                <DropdownMenuItem onClick={() => open("timeout")}>
                                    <HugeiconsIcon icon={ClockPlusIcon} />
                                    Timeout
                                </DropdownMenuItem>
                            ))}
                        {canKick && (
                            <DropdownMenuItem variant="destructive" onClick={() => open("kick")}>
                                <HugeiconsIcon icon={WorkoutKickingIcon} />
                                Kick
                            </DropdownMenuItem>
                        )}
                        {canBan && (
                            <DropdownMenuItem variant="destructive" onClick={() => open("ban")}>
                                <HugeiconsIcon icon={BanIcon} />
                                Ban
                            </DropdownMenuItem>
                        )}
                    </DropdownMenuGroup>
                </DropdownMenuContent>
            </DropdownMenu>

            {/* Kick / ban: an optional reason the member is told. */}
            <ResponsiveDialog
                open={dialog === "kick" || dialog === "ban"}
                onOpenChange={(o) => !o && close()}
                title={dialog === "ban" ? `Ban ${username}` : `Kick ${username}`}
                description={
                    dialog === "ban"
                        ? "They are removed and can't join, apply or use an invite until someone unbans them."
                        : "They are removed now. They can join again later or be invited back."
                }
            >
                <div className="space-y-3 p-2">
                    <label htmlFor="sanction-reason">Reason (shown to them)</label>
                    <textarea
                        id="sanction-reason"
                        className="w-full border rounded-md p-2"
                        rows={3}
                        value={reason}
                        onChange={(e) => setReason(e.target.value)}
                    />
                    <Button
                        className="w-full"
                        variant="destructive"
                        disabled={busy}
                        onClick={() =>
                            dialog === "ban"
                                ? ban.mutate({ username, reason }, feedback(`${username} was banned`))
                                : kick.mutate({ username, reason }, feedback(`${username} was kicked`))
                        }
                    >
                        {dialog === "ban" ? "Ban" : "Kick"}
                    </Button>
                </div>
            </ResponsiveDialog>

            {/* Timeout: how long, and why. */}
            <ResponsiveDialog
                open={dialog === "timeout"}
                onOpenChange={(o) => !o && close()}
                title={`Timeout ${username}`}
                description="They stay a member but can't post, comment or join events until it ends."
            >
                <div className="space-y-3 p-2">
                    <label htmlFor="timeout-length">Length</label>
                    <select
                        id="timeout-length"
                        className="w-full border rounded-md p-2"
                        value={minutes}
                        onChange={(e) => setMinutes(Number(e.target.value))}
                    >
                        {TIMEOUTS.map((t) => (
                            <option key={t.minutes} value={t.minutes}>
                                {t.label}
                            </option>
                        ))}
                    </select>
                    <label htmlFor="timeout-reason">Reason (shown to them)</label>
                    <textarea
                        id="timeout-reason"
                        className="w-full border rounded-md p-2"
                        rows={3}
                        value={reason}
                        onChange={(e) => setReason(e.target.value)}
                    />
                    <Button
                        className="w-full"
                        disabled={busy}
                        onClick={() =>
                            timeout.mutate(
                                { username, duration_minutes: minutes, reason },
                                feedback(`${username} is timed out`),
                            )
                        }
                    >
                        Timeout
                    </Button>
                </div>
            </ResponsiveDialog>

            {/* Leave request: approving removes their roles and records the leave. */}
            <ResponsiveDialog
                open={dialog === "leave"}
                onOpenChange={(o) => !o && close()}
                title={`${username} asked to leave`}
                description="Approving removes their roles and ends their membership. Their history is kept."
            >
                <div className="flex gap-2 p-2">
                    <Button
                        className="flex-1"
                        variant="outline"
                        disabled={busy}
                        onClick={() =>
                            rejectLeave.mutate(member.pending_leave_request!, feedback("Leave request rejected"))
                        }
                    >
                        Reject
                    </Button>
                    <Button
                        className="flex-1"
                        disabled={busy}
                        onClick={() =>
                            approveLeave.mutate(member.pending_leave_request!, feedback(`${username} has left the club`))
                        }
                    >
                        Approve
                    </Button>
                </div>
            </ResponsiveDialog>
        </div>
    );
};

export default MemberActions;
