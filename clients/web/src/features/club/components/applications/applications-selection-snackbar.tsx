/**
 * The bar that slides up while applications are ticked in Submissions: how
 * many, Clear, Interview (when the club interviews), Approve and Reject. It
 * only reports clicks; the page runs the action or opens the approve dialog.
 */
import { HugeiconsIcon } from "@hugeicons/react";
import { Calendar03Icon, Tick02Icon, XIcon } from "@hugeicons/core-free-icons";
import { Button } from "design/components/ui/button";
import AppSnackbar from "@/shared/components/app-snackbar";
import type { ApplicationReviewAction } from "@/features/club/http/applications.http";

type Props = {
    count: number;
    /** Selected ones still pending, so Interview applies to them. */
    pendingCount: number;
    interviewsOn: boolean;
    busy?: boolean;
    onAction: (action: ApplicationReviewAction) => void;
    onClear: () => void;
};

const ApplicationsSelectionSnackbar = ({ count, pendingCount, interviewsOn, busy, onAction, onClear }: Props) => (
    <AppSnackbar open={count > 0}>
        <div className="text-sm">
            <span className="font-medium">{count} selected</span>
        </div>
        <div className="flex items-center gap-2">
            <Button variant="ghost" size="sm" onClick={onClear} disabled={busy}>
                Clear
            </Button>
            {interviewsOn && (
                <Button
                    variant="outline"
                    size="sm"
                    onClick={() => onAction("interview")}
                    disabled={busy || pendingCount === 0}
                >
                    <HugeiconsIcon icon={Calendar03Icon} />
                    {interviewsOn}
                    Interview
                </Button>
            )}
            
            <Button variant="destructive" size="sm" onClick={() => onAction("reject")} disabled={busy}>
                <HugeiconsIcon icon={XIcon} />
                Reject
            </Button>
            <Button size="sm" onClick={() => onAction("approve")} disabled={busy}>
                <HugeiconsIcon icon={Tick02Icon} />
                Approve
            </Button>
        </div>
    </AppSnackbar>
);

export default ApplicationsSelectionSnackbar;
