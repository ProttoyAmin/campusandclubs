/**
 * Confirm kicking, banning or timing out several members, then show how it
 * went (who failed and why). The work itself is `useBulkModeration`.
 */
import React from "react";
import { Button } from "design/components/ui/button";
import { toast } from "design/components/ui/toast";
import ResponsiveDialog from "@/shared/components/responsive-dialog";
import { TIMEOUTS } from "@/features/club/components/club/member-actions";
import { useBulkModeration, type BulkAction } from "@/features/club/hooks/use-bulk-moderation";
import type { Member } from "@/features/club/http/membership.http";

const COPY: Record<BulkAction, { verb: string; past: string; description: string }> = {
    kick: {
        verb: "Kick",
        past: "kicked",
        description: "They are removed now. They can join again later or be invited back.",
    },
    ban: {
        verb: "Ban",
        past: "banned",
        description: "They are removed and can't join, apply or use an invite until someone unbans them.",
    },
    timeout: {
        verb: "Timeout",
        past: "timed out",
        description: "They stay members but can't post, comment or join events until it ends.",
    },
};

type BulkModerationDialogProps = {
    clubId: string;
    /** Which action the dialog is for; null = closed. */
    action: BulkAction | null;
    members: Member[];
    onClose: () => void;
    /** After the run, with the members it worked for (e.g. to deselect them). */
    onDone?: (succeeded: Member[]) => void;
};

export function BulkModerationDialog({ clubId, action, members, onClose, onDone }: BulkModerationDialogProps) {
    const bulk = useBulkModeration(clubId);
    const [reason, setReason] = React.useState("");
    const [minutes, setMinutes] = React.useState(TIMEOUTS[1].minutes);
    const [lastAction, setLastAction] = React.useState<BulkAction>("kick");

    // New action, new form.
    React.useEffect(() => {
        if (!action) return;
        setLastAction(action);
        setReason("");
        setMinutes(TIMEOUTS[1].minutes);
        bulk.reset();
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [action]);

    const shown = action ?? lastAction;
    const copy = COPY[shown];
    const count = members.length;
    const label = `${count} member${count === 1 ? "" : "s"}`;

    const run = async () => {
        if (!action) return;
        const result = await bulk.run(action, members, { reason, durationMinutes: minutes });
        onDone?.(result.succeeded);
        if (result.failed.length === 0) {
            toast.add({ title: `${result.succeeded.length} ${copy.past}`, type: "success" });
            onClose();
        }
    };

    return (
        <ResponsiveDialog
            open={action !== null}
            onOpenChange={(open) => !open && !bulk.running && onClose()}
            title={`${copy.verb} ${label}`}
            description={copy.description}
            guardDirty={false}
        >
            {bulk.finished ? (
                <div className="space-y-3 p-2 text-sm">
                    <p>
                        {bulk.succeeded.length} {copy.past}, {bulk.failed.length} failed.
                    </p>
                    <ul className="max-h-48 space-y-1 overflow-y-auto">
                        {bulk.failed.map(({ member, message }) => (
                            <li key={member.id}>
                                <span className="font-medium">{member.username}</span>
                                <span className="text-muted-foreground">: {message}</span>
                            </li>
                        ))}
                    </ul>
                    <Button className="w-full" variant="outline" onClick={onClose}>
                        Close
                    </Button>
                </div>
            ) : (
                <div className="space-y-3 p-2">
                    <p className="text-sm text-muted-foreground">
                        {members.map((m) => m.username).join(", ")}
                    </p>
                    {shown === "timeout" && (
                        <>
                            <label htmlFor="bulk-timeout-length">Length</label>
                            <select
                                id="bulk-timeout-length"
                                className="w-full rounded-md border p-2"
                                value={minutes}
                                disabled={bulk.running}
                                onChange={(e) => setMinutes(Number(e.target.value))}
                            >
                                {TIMEOUTS.map((t) => (
                                    <option key={t.minutes} value={t.minutes}>
                                        {t.label}
                                    </option>
                                ))}
                            </select>
                        </>
                    )}
                    <label htmlFor="bulk-reason">Reason (shown to them)</label>
                    <textarea
                        id="bulk-reason"
                        className="w-full rounded-md border p-2"
                        rows={3}
                        value={reason}
                        disabled={bulk.running}
                        onChange={(e) => setReason(e.target.value)}
                    />
                    <Button
                        className="w-full"
                        variant={shown === "timeout" ? "default" : "destructive"}
                        disabled={bulk.running || count === 0}
                        onClick={run}
                    >
                        {bulk.running ? `${copy.verb}ing ${bulk.done}/${bulk.total}...` : `${copy.verb} ${label}`}
                    </Button>
                </div>
            )}
        </ResponsiveDialog>
    );
}

export default BulkModerationDialog;
