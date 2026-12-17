/**
 * Columns of the Submissions table (membership applications). Only open
 * applications (pending, interview) can be ticked: they're the ones the
 * snackbar's Approve / Interview / Reject apply to.
 */
import { createDataTableColumnHelper, DataTableColumnHeader } from "design/components/ui/data-table";
import { Avatar, AvatarFallback, AvatarImage } from "design/components/ui/avatar";
import { Badge } from "design/components/ui/badge";
import { Button } from "design/components/ui/button";
import { Checkbox } from "design/components/ui/checkbox";
import { HugeiconsIcon } from "@hugeicons/react";
import { FileTextIcon } from "@hugeicons/core-free-icons";
import { getTimeAgo } from "@/utils/format-date";
import {
    OPEN_APPLICATION_STATUSES,
    type ApplicationStatus,
    type Applications,
} from "@/features/club/http/applications.http";

export const isOpenApplication = (application: Applications) =>
    OPEN_APPLICATION_STATUSES.includes(application.status);

export const STATUS_LABEL: Record<ApplicationStatus, string> = {
    pending: "Pending",
    interview_scheduled: "Interview",
    approved: "Approved",
    rejected: "Rejected",
    withdrawn: "Withdrawn",
};

const STATUS_CLASS: Record<ApplicationStatus, string> = {
    pending: "text-orange-500",
    interview_scheduled: "text-blue-500",
    approved: "text-green-500",
    rejected: "text-red-500",
    withdrawn: "text-muted-foreground",
};

export type ApplicationsTableContext = {
    /** Show the row checkboxes (applications.review). */
    selectable: boolean;
    /** Open the answers of one application. */
    onOpenAnswers: (application: Applications) => void;
};

const col = createDataTableColumnHelper<Applications>();

export function applicationsTableColumns(ctx: ApplicationsTableContext) {
    const selectColumn = col.display({
        id: "select",
        header: ({ table }) => (
            <Checkbox
                checked={table.getIsAllRowsSelected()}
                indeterminate={table.getIsSomeRowsSelected()}
                onCheckedChange={(checked) => table.toggleAllRowsSelected(checked === true)}
                aria-label="Select all open applications"
            />
        ),
        cell: ({ row }) => (
            <div onClick={(e) => e.stopPropagation()}>
                <Checkbox
                    checked={row.getIsSelected()}
                    disabled={!row.getCanSelect()}
                    onCheckedChange={(checked) => row.toggleSelected(checked === true)}
                    aria-label={`Select ${row.original.applicant.username}`}
                />
            </div>
        ),
        enableSorting: false,
    });

    return col.columns([
        ...(ctx.selectable ? [selectColumn] : []),
        col.accessor((a) => a.applicant.username, {
            id: "applicant",
            header: "Applicant",
            filterFn: "includesString",
            enableSorting: false,
            cell: ({ row }) => {
                const { applicant } = row.original;
                return (
                    <div className="flex items-center gap-2 font-medium">
                        <Avatar>
                            <AvatarImage src={applicant.avatar ?? undefined} />
                            <AvatarFallback>{applicant.username?.[0]?.toUpperCase()}</AvatarFallback>
                        </Avatar>
                        {applicant.username}
                    </div>
                );
            },
        }),
        col.accessor("status", {
            header: "Status",
            enableSorting: false,
            // Filter value: the statuses to show (none = all).
            filterFn: (row, _columnId, filterValue) => {
                const statuses = filterValue as ApplicationStatus[] | undefined;
                return !statuses || statuses.length === 0 || statuses.includes(row.original.status);
            },
            cell: ({ row }) => (
                <Badge variant="outline" className={`rounded-sm ${STATUS_CLASS[row.original.status]}`}>
                    {STATUS_LABEL[row.original.status] ?? row.original.status}
                </Badge>
            ),
        }),
        col.accessor((a) => Date.parse(a.created_at), {
            id: "created_at",
            header: ({ column }) => <DataTableColumnHeader column={column} title="Applied" />,
            sortFn: (a, b) => Date.parse(a.original.created_at) - Date.parse(b.original.created_at),
            cell: ({ row }) => (
                <span className="text-muted-foreground text-sm">{getTimeAgo(row.original.created_at)}</span>
            ),
        }),
        col.display({
            id: "answers",
            header: "Answers",
            cell: ({ row }) => {
                const application = row.original;
                return (
                    <div className="flex items-center gap-2" onClick={(e) => e.stopPropagation()}>
                        {application.message && (
                            <span className="text-muted-foreground line-clamp-2 max-w-50 text-sm">
                                {application.message}
                            </span>
                        )}
                        {application.submission && (
                            <Button
                                size="icon"
                                variant="ghost"
                                aria-label={`Answers from ${application.applicant.username}`}
                                onClick={() => ctx.onOpenAnswers(application)}
                            >
                                <HugeiconsIcon icon={FileTextIcon} />
                            </Button>
                        )}
                        {!application.message && !application.submission && (
                            <span className="text-muted-foreground">—</span>
                        )}
                    </div>
                );
            },
        }),
        col.display({
            id: "reviewed_by",
            header: "Reviewed by",
            cell: ({ row }) => {
                const reviewer = row.original.reviewed_by;
                if (!row.original.reviewed_at || !reviewer) return <span className="text-muted-foreground">—</span>;
                return (
                    <div className="flex items-center gap-2">
                        <Avatar className="size-6">
                            <AvatarImage src={reviewer.avatar ?? undefined} />
                            <AvatarFallback>{reviewer.username?.[0]?.toUpperCase()}</AvatarFallback>
                        </Avatar>
                        <span className="text-sm">{reviewer.username}</span>
                    </div>
                );
            },
        }),
    ]);
}
