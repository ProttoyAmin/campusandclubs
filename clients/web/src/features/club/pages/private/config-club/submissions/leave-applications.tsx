/**
 * /config/submissions/leave-applications/: members asking to leave
 * (leaves.review), laid out like the membership applications table.
 * Approving removes the member's roles and records the leave.
 */
import JsonDump, { dump } from "@/features/club/components/debug/json-dump";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import {
    Table,
    TableBody,
    TableCaption,
    TableCell,
    TableHead,
    TableHeader,
    TableRow,
} from "design/components/ui/table";
import { Avatar, AvatarFallback, AvatarImage } from "design/components/ui/avatar";
import { Badge } from "design/components/ui/badge";
import { Button } from "design/components/ui/button";
import {
    DropdownMenu,
    DropdownMenuContent,
    DropdownMenuGroup,
    DropdownMenuItem,
    DropdownMenuTrigger,
} from "design/components/ui/dropdown-menu";
import { toast } from "design/components/ui/toast";
import { HugeiconsIcon } from "@hugeicons/react";
import { UserListIcon } from "@hugeicons/core-free-icons";
import { ChevronDownIcon } from "lucide-react";
import EmptyState from "@/shared/components/empty-state";
import { paths } from "@/settings/routes";
import { useClubConfigOutlet } from "@/features/club/context/club-layout-context";
import { useLeaveApplications } from "@/features/club/hooks/admin.hooks";
import { useApproveLeaveMutation, useRejectLeaveMutation } from "@/features/club/mutations";
import { apiErrorMessage } from "@/features/club/components/forms/settings-save-bar";
import type { LeaveApplicationStatus } from "@/features/club/types/admin";
import { userInitial, userLabel } from "@/utils/unavailable-user";

type StatusFilter = "all" | LeaveApplicationStatus;

const FILTERS: { label: string; value: StatusFilter }[] = [
    { label: "All", value: "all" },
    { label: "Pending", value: "pending" },
    { label: "Approved", value: "approved" },
    { label: "Rejected", value: "rejected" },
    { label: "Withdrawn", value: "withdrawn" },
];

const STATUS_CLASS: Record<LeaveApplicationStatus, string> = {
    pending: "text-orange-500",
    approved: "text-green-500",
    rejected: "text-red-500",
    withdrawn: "text-muted-foreground",
};

const LeaveApplications = () => {
    const { club } = useClubConfigOutlet();
    const clubId = club?.id ?? "";
    const clubSlug = club?.slug ?? "";
    const navigate = useNavigate();
    const [statusFilter, setStatusFilter] = useState<StatusFilter>("pending");
    const leavesQuery = useLeaveApplications(
        club?.id,
        statusFilter === "all" ? undefined : statusFilter,
    );
    const { data: applications, isLoading } = leavesQuery;
    const approve = useApproveLeaveMutation(clubId);
    const reject = useRejectLeaveMutation(clubId);

    const notify = (title: string) => ({
        onSuccess: () => toast.add({ title, type: "success" }),
        onError: (e: unknown) => toast.add({ title: apiErrorMessage(e), type: "error" }),
    });

    const currentLabel = FILTERS.find((f) => f.value === statusFilter)?.label ?? "All";

    const header = (
        <>
        <JsonDump label={`GET leave-applications/?status=${statusFilter}`} value={dump(leavesQuery)} />
        <JsonDump label="POST approve (last response)" value={dump(approve)} />
        <JsonDump label="POST reject (last response)" value={dump(reject)} />
        <div className="flex items-center justify-end gap-4 pb-4">
            <Button variant="outline" onClick={() => navigate(paths.private.club.submissions.base(clubSlug))}>
                Membership applications
            </Button>
            <DropdownMenu>
                <DropdownMenuTrigger>
                    <Button variant="glass" className={"rounded-full"}>
                        {currentLabel}
                        <ChevronDownIcon />
                    </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end">
                    <DropdownMenuGroup>
                        {FILTERS.map((filter) => (
                            <DropdownMenuItem key={filter.value} onClick={() => setStatusFilter(filter.value)}>
                                {filter.label}
                            </DropdownMenuItem>
                        ))}
                    </DropdownMenuGroup>
                </DropdownMenuContent>
            </DropdownMenu>
        </div>
        </>
    );

    if (isLoading) return <>{header}Loading...</>;

    if (!applications || applications.length === 0) {
        return (
            <div className="relative min-h-full">
                {header}
                <EmptyState
                    title="No Leave Requests"
                    description={statusFilter === "all" ? "No member has asked to leave" : `No ${statusFilter} leave requests`}
                    icon={<HugeiconsIcon icon={UserListIcon} />}
                />
            </div>
        );
    }

    return (
        <div className="relative min-h-full">
            {header}
            <Table>
                <TableCaption>
                    <span className="text-muted-foreground">Showing {applications.length} leave requests</span>
                </TableCaption>
                <TableHeader>
                    <TableRow>
                        <TableHead className="w-25">Member</TableHead>
                        <TableHead>Status</TableHead>
                        <TableHead>Requested at</TableHead>
                        <TableHead>Reason</TableHead>
                        <TableHead>Current roles</TableHead>
                        <TableHead className="text-right">Reviewed By</TableHead>
                        <TableHead className="text-right">Actions</TableHead>
                    </TableRow>
                </TableHeader>
                <TableBody>
                    {applications.map((application) => (
                        <TableRow key={application.id}>
                            <TableCell className="font-medium">
                                <div className="flex items-center gap-2 justify-start">
                                    <Avatar>
                                        <AvatarImage src={application.applicant.avatar ?? undefined} />
                                        <AvatarFallback>{userInitial(application.applicant)}</AvatarFallback>
                                    </Avatar>
                                    {userLabel(application.applicant)}
                                </div>
                            </TableCell>
                            <TableCell className={STATUS_CLASS[application.status]}>{application.status}</TableCell>
                            <TableCell>
                                {new Date(application.created_at).toLocaleDateString("en-US", {
                                    year: "numeric",
                                    month: "short",
                                    day: "numeric",
                                })}
                            </TableCell>
                            <TableCell>
                                <span className="text-muted-foreground line-clamp-2 max-w-50">{application.reason || "—"}</span>
                            </TableCell>
                            <TableCell>
                                <div className="flex items-center gap-1 flex-wrap">
                                    {(application.current_roles ?? []).map((role) => (
                                        <Badge key={role.id} variant="outline" className="rounded-sm flex items-center gap-1">
                                            <div className="size-2 rounded-full" style={{ backgroundColor: role.color ?? undefined }} />
                                            {role.name}
                                        </Badge>
                                    ))}
                                </div>
                            </TableCell>
                            <TableCell className="text-right">
                                {application.reviewed_by ? userLabel(application.reviewed_by) : <span className="text-muted-foreground">---</span>}
                            </TableCell>
                            <TableCell className="text-right">
                                {application.status === "pending" && (
                                    <div className="flex items-center justify-end gap-2">
                                        <Button
                                            size="sm"
                                            variant="outline"
                                            disabled={approve.isPending || reject.isPending}
                                            onClick={() =>
                                                approve.mutate(application.id, notify(`${userLabel(application.applicant)} has left the club`))
                                            }
                                        >
                                            Approve
                                        </Button>
                                        <Button
                                            size="sm"
                                            variant="destructive"
                                            disabled={approve.isPending || reject.isPending}
                                            onClick={() => reject.mutate(application.id, notify("Leave request rejected"))}
                                        >
                                            Reject
                                        </Button>
                                    </div>
                                )}
                            </TableCell>
                        </TableRow>
                    ))}
                </TableBody>
            </Table>
        </div>
    );
};

export default LeaveApplications;
