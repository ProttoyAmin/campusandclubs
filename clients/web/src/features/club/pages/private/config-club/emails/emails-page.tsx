/**
 * /clubs/:slug/config/emails/: the emails this club sent and how they did.
 * Admins see every email; someone with only "Send emails" sees their own
 * (the server decides). Click a row for its recipients.
 */
import React from "react";
import { HugeiconsIcon } from "@hugeicons/react";
import { Mail01Icon } from "@hugeicons/core-free-icons";
import { Button } from "design/components/ui/button";
import { Input } from "design/components/ui/input";
import { Skeleton } from "design/components/ui/skeleton";
import {
    Select,
    SelectContent,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from "design/components/ui/select";
import EmptyState from "@/shared/components/empty-state";
import ResponsiveDialog from "@/shared/components/responsive-dialog";
import { useDebouncedValue } from "@/shared/hooks/use-debounced";
import { useClubConfigOutlet } from "@/features/club/context/club-layout-context";
import { useClubEmails, useClubEmailStats } from "@/features/club/hooks/email.hooks";
import type { ClubEmailListParams, ClubEmailStatus } from "@/features/club/types/email";
import ClubEmailDetail from "@/features/club/components/email/club-email-detail";
import {
    EMAIL_STATUS_OPTIONS,
    EmailStatusBadge,
    formatDateTime,
    formatRate,
    statsLine,
} from "@/features/club/components/email/email-status";

const PAGE_SIZE = 10;
const ALL = "all";
/** Labels for the status filter's trigger (it shows the value otherwise). */
const STATUS_ITEMS = [{ value: ALL, label: "All statuses" }, ...EMAIL_STATUS_OPTIONS];

/** Filters, the page and the open email: everything the page owns. */
function useEmailsPageState() {
    const [search, setSearch] = React.useState("");
    const [status, setStatus] = React.useState<ClubEmailStatus | typeof ALL>(ALL);
    const [page, setPage] = React.useState(1);
    const [openId, setOpenId] = React.useState<string | null>(null);
    const debouncedSearch = useDebouncedValue(search.trim(), 300);

    // A new filter starts from the first page.
    React.useEffect(() => setPage(1), [debouncedSearch, status]);

    const params: ClubEmailListParams = {
        page,
        page_size: PAGE_SIZE,
        ...(status !== ALL && { status }),
        ...(debouncedSearch && { search: debouncedSearch }),
    };
    const filtered = status !== ALL || Boolean(debouncedSearch);
    const clearFilters = () => {
        setSearch("");
        setStatus(ALL);
    };
    return { search, setSearch, status, setStatus, page, setPage, openId, setOpenId, params, filtered, clearFilters };
}

const StatCard = ({ label, value, hint }: { label: string; value: React.ReactNode; hint?: string }) => (
    <div className="rounded-md border p-3 flex flex-col gap-0.5">
        <span className="text-xs text-muted-foreground">{label}</span>
        <span className="text-lg font-semibold">{value}</span>
        {hint && <span className="text-xs text-muted-foreground">{hint}</span>}
    </div>
);

const EmailTotals = ({ slug }: { slug: string }) => {
    const { data, isPending, isError } = useClubEmailStats(slug);
    if (isError) return null; // the list below shows the error
    if (isPending) {
        return (
            <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
                {Array.from({ length: 4 }, (_, i) => <Skeleton key={i} className="h-20" />)}
            </div>
        );
    }
    const r = data.recipients;
    return (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
            <StatCard
                label="Emails"
                value={data.emails}
                hint={data.last_sent_at ? `Last ${formatDateTime(data.last_sent_at)}` : undefined}
            />
            <StatCard label="Recipients" value={r.total} hint={`${r.accepted} sent`} />
            <StatCard label="Success rate" value={formatRate(r.success_rate)} hint={`${r.failed + r.bounced} failed`} />
            <StatCard label="Open rate" value={formatRate(r.open_rate)} hint={`${r.delivered} delivered`} />
        </div>
    );
};

const ClubEmailsPage = () => {
    const { club } = useClubConfigOutlet();
    const slug = club?.slug;
    const state = useEmailsPageState();
    const { data, isPending, isError, error, refetch, isFetching, isPlaceholderData } =
        useClubEmails(slug, state.params);

    const emails = data?.results ?? [];
    const pageCount = data ? Math.max(1, Math.ceil(data.count / PAGE_SIZE)) : 1;

    if (!slug) return null;

    let list: React.ReactNode;
    if (isPending) {
        list = (
            <div className="flex flex-col gap-2">
                {Array.from({ length: 4 }, (_, i) => <Skeleton key={i} className="h-16" />)}
            </div>
        );
    } else if (isError) {
        list = (
            <div className="flex flex-col items-center gap-2 py-10 text-sm">
                <p className="text-destructive">{error?.message ?? "Couldn't load emails."}</p>
                <Button variant="outline" size="sm" onClick={() => refetch()} disabled={isFetching}>
                    Try again
                </Button>
            </div>
        );
    } else if (emails.length === 0) {
        list = state.filtered ? (
            <EmptyState
                title="No matches"
                description="No emails match these filters."
                icon={<HugeiconsIcon icon={Mail01Icon} />}
            />
        ) : (
            <EmptyState
                title="No emails yet"
                description="Emails sent to members from the Members page show up here."
                icon={<HugeiconsIcon icon={Mail01Icon} />}
            />
        );
    } else {
        list = (
            <ul className={`flex flex-col divide-y rounded-md border ${isPlaceholderData ? "opacity-60" : ""}`}>
                {emails.map((email) => (
                    <li key={email.id}>
                        <button
                            type="button"
                            onClick={() => state.setOpenId(email.id)}
                            className="w-full text-left flex items-center justify-between gap-3 p-3 hover:bg-accent/50"
                        >
                            <div className="min-w-0 flex flex-col gap-0.5">
                                <p className="text-sm font-medium truncate">{email.title}</p>
                                <p className="text-xs text-muted-foreground truncate">
                                    {email.sender?.username ?? "Unknown"} · {formatDateTime(email.created_at)}
                                </p>
                                <p className="text-xs text-muted-foreground">{statsLine(email.stats)}</p>
                            </div>
                            <div className="flex flex-col items-end gap-1 shrink-0">
                                <EmailStatusBadge status={email.status} />
                                <span className="text-xs text-muted-foreground">
                                    {formatRate(email.stats.success_rate)} success
                                </span>
                            </div>
                        </button>
                    </li>
                ))}
            </ul>
        );
    }

    return (
        <div className="flex flex-col gap-4 min-h-0 overflow-y-auto">
            <EmailTotals slug={slug} />

            <div className="flex gap-2">
                <Input
                    placeholder="Search by subject..."
                    value={state.search}
                    onChange={(e) => state.setSearch(e.target.value)}
                />
                <Select
                    items={STATUS_ITEMS}
                    value={state.status}
                    onValueChange={(value) => state.setStatus((value ?? ALL) as ClubEmailStatus | typeof ALL)}
                >
                    <SelectTrigger className="w-40 shrink-0">
                        <SelectValue placeholder="Status" />
                    </SelectTrigger>
                    <SelectContent>
                        <SelectItem value={ALL}>All statuses</SelectItem>
                        {EMAIL_STATUS_OPTIONS.map((option) => (
                            <SelectItem key={option.value} value={option.value}>
                                {option.label}
                            </SelectItem>
                        ))}
                    </SelectContent>
                </Select>
                {state.filtered && (
                    <Button variant="ghost" onClick={state.clearFilters}>
                        Clear
                    </Button>
                )}
            </div>

            {list}

            {data && data.count > PAGE_SIZE && (
                <div className="flex items-center justify-between text-sm">
                    <Button
                        variant="outline"
                        size="sm"
                        disabled={state.page <= 1 || isPlaceholderData}
                        onClick={() => state.setPage((p) => p - 1)}
                    >
                        Previous
                    </Button>
                    <span className="text-muted-foreground">
                        Page {state.page} of {pageCount}
                    </span>
                    <Button
                        variant="outline"
                        size="sm"
                        disabled={!data.next || isPlaceholderData}
                        onClick={() => state.setPage((p) => p + 1)}
                    >
                        Next
                    </Button>
                </div>
            )}

            <ResponsiveDialog
                open={state.openId !== null}
                onOpenChange={(open) => !open && state.setOpenId(null)}
                title="Email details"
                size="lg"
            >
                {state.openId && <ClubEmailDetail slug={slug} emailId={state.openId} />}
            </ResponsiveDialog>
        </div>
    );
};

export default ClubEmailsPage;
