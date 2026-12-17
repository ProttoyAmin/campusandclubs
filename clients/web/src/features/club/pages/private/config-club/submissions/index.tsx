/**
 * /config/submissions/: membership applications as a data table. Ticking
 * open applications (pending, interview) brings up the selection snackbar:
 * Approve (optionally into units), Interview (when the club interviews) and
 * Reject, all through POST applications/review/. Each application is checked
 * on its own, so the toast says how many went through and how many were
 * skipped, and why.
 */
import React from "react";
import { useNavigate } from "react-router-dom";
import { HugeiconsIcon } from "@hugeicons/react";
import { UserListIcon } from "@hugeicons/core-free-icons";
import { ChevronDownIcon } from "lucide-react";
import { toast } from "design/components/ui/toast";
import { Button } from "design/components/ui/button";
import { Card, CardContent } from "design/components/ui/card";
import {
    DataTable,
    type RowSelectionState,
} from "design/components/ui/data-table";
import {
    DropdownMenu,
    DropdownMenuCheckboxItem,
    DropdownMenuContent,
    DropdownMenuGroup,
    DropdownMenuTrigger,
} from "design/components/ui/dropdown-menu";
import EmptyState from "@/shared/components/empty-state";
import ResponsiveDialog from "@/shared/components/responsive-dialog";
import { paths } from "@/settings/routes";
import { useClubConfigOutlet } from "@/features/club/context/club-layout-context";
import { useClubAccess } from "@/features/club/access";
import { useApplications } from "@/features/club/hooks/applications.hooks";
import { useReviewApplicationsMutation } from "@/features/club/mutations";
import { apiErrorMessage } from "@/features/club/components/forms/settings-save-bar";
import type {
    ApplicationReviewAction,
    ApplicationReviewResult,
    ApplicationStatus,
    Applications,
} from "@/features/club/http/applications.http";
import {
    applicationsTableColumns,
    isOpenApplication,
    STATUS_LABEL,
} from "@/features/club/components/applications/applications-table-columns";
import ApplicationsSelectionSnackbar from "@/features/club/components/applications/applications-selection-snackbar";
import ApproveApplicationsDialog from "@/features/club/components/applications/approve-applications-dialog";
import { useLeaveApplications } from "@/features/club/hooks/admin.hooks";
import { Badge } from "design/components/ui/badge";

const STATUSES = Object.keys(STATUS_LABEL) as ApplicationStatus[];

const DONE_VERB: Record<ApplicationReviewAction, string> = {
    approve: "approved",
    interview: "moved to interview",
    reject: "rejected",
};

const StatusFilter = ({
    value,
    onChange,
}: {
    value: ApplicationStatus[];
    onChange: (next: ApplicationStatus[]) => void;
}) => {
    const label =
        value.length === 0
            ? "All statuses"
            : value.map((s) => STATUS_LABEL[s]).join(", ");
    return (
        <DropdownMenu>
            <DropdownMenuTrigger
                render={<Button variant="outline" className="rounded-full" />}
            >
                {label}
                <ChevronDownIcon />
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-48">
                <DropdownMenuGroup>
                    {STATUSES.map((status) => (
                        <DropdownMenuCheckboxItem
                            key={status}
                            checked={value.includes(status)}
                            onCheckedChange={(on) =>
                                onChange(
                                    on ? [...value, status] : value.filter((s) => s !== status),
                                )
                            }
                        >
                            {STATUS_LABEL[status]}
                        </DropdownMenuCheckboxItem>
                    ))}
                </DropdownMenuGroup>
            </DropdownMenuContent>
        </DropdownMenu>
    );
};

const AnswersDialog = ({
    application,
    onClose,
}: {
    application: Applications | null;
    onClose: () => void;
}) => (
    <ResponsiveDialog
        open={Boolean(application)}
        onOpenChange={(open) => !open && onClose()}
        title={
            application ? `${application.applicant.username}'s answers` : "Answers"
        }
    >
        <div className="space-y-2">
            {application?.submission?.answers.map((answer) => (
                <Card key={answer.question_id}>
                    <CardContent>
                        <p className="font-semibold">{answer.question}</p>
                        <p className="text-sm text-muted-foreground">
                            {answer.answer || "—"}
                        </p>
                    </CardContent>
                </Card>
            ))}
        </div>
    </ResponsiveDialog>
);

const ApplicationSubmissions = () => {
    const navigate = useNavigate();
    const { club } = useClubConfigOutlet();
    const clubId = club?.id ?? "";
    const { data: applications, isLoading } = useApplications(clubId);
    const leavesQuery = useLeaveApplications(club?.id ?? "");
    const review = useReviewApplicationsMutation(clubId);
    const { can } = useClubAccess();
    const canReview = can("applications.review");
    const canReviewLeaves = can("leaves.review");
    const interviewsOn = Boolean(club?.modules?.includes("interviews"));
    const unitsOn = Boolean(club?.modules?.includes("units"));

    const [statuses, setStatuses] = React.useState<ApplicationStatus[]>([
        "pending",
        "interview_scheduled",
    ]);
    const [rowSelection, setRowSelection] = React.useState<RowSelectionState>({});
    const [answersOf, setAnswersOf] = React.useState<Applications | null>(null);
    const [approveOpen, setApproveOpen] = React.useState(false);

    const rows = React.useMemo(
        () =>
            (applications ?? []).filter(
                (a) => statuses.length === 0 || statuses.includes(a.status),
            ),
        [applications, statuses],
    );

    // Only open applications stay selected (after a refetch, decided ones drop out).
    const selected = React.useMemo(
        () =>
            (applications ?? []).filter(
                (a) => rowSelection[String(a.id)] && isOpenApplication(a),
            ),
        [applications, rowSelection],
    );
    const pendingCount = selected.filter((a) => a.status === "pending").length;

    const columns = React.useMemo(
        () =>
            applicationsTableColumns({
                selectable: canReview,
                onOpenAnswers: setAnswersOf,
            }),
        [canReview],
    );

    const run = (action: ApplicationReviewAction, unitIds: number[] = []) => {
        const ids = (
            action === "interview"
                ? selected.filter((a) => a.status === "pending")
                : selected
        ).map((a) => Number(a.id));
        review.mutate(
            {
                action,
                application_ids: ids,
                ...(unitIds.length ? { unit_ids: unitIds } : {}),
            },
            {
                onSuccess: (result: ApplicationReviewResult) => {
                    const done = result.done.length;
                    const skipped = result.skipped.length;
                    toast.add({
                        title: `${done} application${done === 1 ? "" : "s"} ${DONE_VERB[action]}`,
                        description: skipped
                            ? `${skipped} skipped: ${[...new Set(result.skipped.map((s) => s.reason))].join(" ")}`
                            : undefined,
                        type: done ? "success" : "warning",
                    });
                    setRowSelection((current) => {
                        const next = { ...current };
                        for (const id of result.done) delete next[String(id)];
                        return next;
                    });
                    setApproveOpen(false);
                },
                onError: (error) =>
                    toast.add({
                        title: apiErrorMessage(error, "Couldn't update the applications."),
                        type: "error",
                    }),
            },
        );
    };

    const onAction = (action: ApplicationReviewAction) => {
        if (action === "approve") setApproveOpen(true);
        else run(action);
    };

    const links = (
        <>
            {/* <Button
                variant="outline"
                onClick={() =>
                    navigate(paths.private.club.submissions.form(club?.slug))
                }
            >
                Forms
            </Button> */}
            {canReviewLeaves && (
                <Button
                    variant="outline"
                    onClick={() =>
                        navigate(paths.private.club.submissions.leaves(club?.slug))
                    }
                >
                    Leave applications
                    <Badge className="" variant="ghost">
                        {leavesQuery.data?.length ?? 0}
                    </Badge>
                </Button>
            )}
        </>
    );

    if (isLoading) return <>Loading...</>;

    if (!applications || applications.length === 0) {
        return (
            <div className="w-full">
                <EmptyState
                    title="No Applications"
                    description="No membership applications yet"
                    icon={<HugeiconsIcon icon={UserListIcon} />}
                >
                    {links}
                </EmptyState>
            </div>
        );
    }

    return (
        <div className="relative min-h-full pb-24">
            <DataTable
                columns={columns}
                data={rows}
                getRowId={(a) => String(a.id)}
                {...(canReview
                    ? {
                        rowSelection,
                        onRowSelectionChange: setRowSelection,
                        enableRowSelection: isOpenApplication,
                    }
                    : { enableRowSelection: false })}
                searchColumn="applicant"
                searchPlaceholder="Search by username…"
                toolbar={
                    <div className="ml-auto flex items-center gap-2">
                        {links}
                        <StatusFilter value={statuses} onChange={setStatuses} />
                    </div>
                }
                emptyMessage="No applications match."
                footer={
                    <p className="text-center text-sm text-muted-foreground">
                        Showing {rows.length} of {applications.length} applications
                    </p>
                }
            />

            <AnswersDialog
                application={answersOf}
                onClose={() => setAnswersOf(null)}
            />
            <pre>{JSON.stringify(selected, null, 3)}</pre>

            {canReview && (
                <>
                    <ApplicationsSelectionSnackbar
                        count={selected.length}
                        pendingCount={pendingCount}
                        interviewsOn={interviewsOn}
                        busy={review.isPending}
                        onAction={onAction}
                        onClear={() => setRowSelection({})}
                    />
                    <ApproveApplicationsDialog
                        open={approveOpen}
                        onOpenChange={setApproveOpen}
                        clubId={clubId}
                        unitsOn={unitsOn}
                        count={selected.length}
                        needInterview={
                            interviewsOn && club?.preferences?.requires_interview
                                ? pendingCount
                                : 0
                        }
                        busy={review.isPending}
                        onConfirm={(unitIds) => run("approve", unitIds)}
                    />
                </>
            )}
        </div>
    );
};

export default ApplicationSubmissions;
