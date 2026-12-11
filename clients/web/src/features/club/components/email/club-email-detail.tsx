/**
 * One sent email: what was written, how delivery went, and every copy.
 * Loads by id, so it can sit in a dialog, a drawer or its own page.
 */
import { Button } from "design/components/ui/button";
import { Skeleton } from "design/components/ui/skeleton";
import { Avatar, AvatarFallback, AvatarImage } from "design/components/ui/avatar";
import { useClubEmail } from "@/features/club/hooks/email.hooks";
import type { ClubEmailRecipient, EmailStats } from "@/features/club/types/email";
import {
    EmailStatusBadge,
    RecipientStatusBadge,
    formatDateTime,
    formatRate,
} from "./email-status";

/** The newest thing that happened to a copy. */
const lastActivity = (r: ClubEmailRecipient) =>
    r.complained_at ?? r.bounced_at ?? r.failed_at ?? r.clicked_at ?? r.opened_at ??
    r.delivered_at ?? r.sent_at ?? null;

export const EmailStatGrid = ({ stats }: { stats: EmailStats }) => {
    const cells = [
        { label: "Recipients", value: stats.total },
        { label: "Success", value: formatRate(stats.success_rate) },
        { label: "Delivered", value: `${stats.delivered} · ${formatRate(stats.delivery_rate)}` },
        { label: "Opened", value: `${stats.opened} · ${formatRate(stats.open_rate)}` },
        { label: "Clicked", value: `${stats.clicked} · ${formatRate(stats.click_rate)}` },
        { label: "Failed / bounced", value: stats.failed + stats.bounced },
    ];
    return (
        <dl className="grid grid-cols-2 sm:grid-cols-3 gap-2">
            {cells.map((cell) => (
                <div key={cell.label} className="rounded-md border p-3">
                    <dt className="text-xs text-muted-foreground">{cell.label}</dt>
                    <dd className="text-sm font-semibold">{cell.value}</dd>
                </div>
            ))}
        </dl>
    );
};

const ClubEmailDetail = ({ slug, emailId }: { slug: string; emailId: string }) => {
    const { data: email, isPending, isError, error, refetch, isFetching } = useClubEmail(slug, emailId);

    if (isPending) {
        return (
            <div className="flex flex-col gap-3">
                <Skeleton className="h-6 w-2/3" />
                <Skeleton className="h-20 w-full" />
                <Skeleton className="h-40 w-full" />
            </div>
        );
    }

    if (isError) {
        return (
            <div className="flex flex-col items-center gap-2 py-6 text-sm">
                <p className="text-destructive">{error?.message ?? "Couldn't load this email."}</p>
                <Button variant="outline" size="sm" onClick={() => refetch()} disabled={isFetching}>
                    Try again
                </Button>
            </div>
        );
    }

    return (
        <div className="flex flex-col gap-4 min-w-0">
            <div className="flex flex-col gap-1">
                <div className="flex items-center gap-2">
                    <h3 className="font-semibold truncate">{email.title}</h3>
                    <EmailStatusBadge status={email.status} />
                </div>
                <p className="text-xs text-muted-foreground">
                    {email.sender ? `By ${email.sender.username} · ` : ""}
                    {formatDateTime(email.created_at)}
                    {email.sent_at ? ` · finished ${formatDateTime(email.sent_at)}` : ""}
                </p>
            </div>

            <p className="whitespace-pre-wrap text-sm rounded-md bg-muted/50 p-3 max-h-48 overflow-y-auto">
                {email.message}
            </p>

            <EmailStatGrid stats={email.stats} />

            <section className="flex flex-col gap-2">
                <h4 className="text-sm font-medium">Recipients ({email.recipients.length})</h4>
                <ul className="flex flex-col divide-y rounded-md border max-h-80 overflow-y-auto">
                    {email.recipients.map((r) => (
                        <li key={r.id} className="flex items-center justify-between gap-3 p-2.5">
                            <div className="flex items-center gap-2.5 min-w-0">
                                <Avatar className="size-7">
                                    <AvatarImage src={r.user?.avatar ?? undefined} />
                                    <AvatarFallback>
                                        {(r.user?.username ?? r.address)[0]?.toUpperCase()}
                                    </AvatarFallback>
                                </Avatar>
                                <div className="min-w-0">
                                    <p className="text-sm truncate">
                                        {r.user?.username ?? r.address}
                                        {r.recipient_type !== "to" && (
                                            <span className="ml-1.5 text-xs uppercase text-muted-foreground">
                                                {r.recipient_type}
                                            </span>
                                        )}
                                    </p>
                                    <p className="text-xs text-muted-foreground truncate">
                                        {r.last_error || formatDateTime(lastActivity(r))}
                                    </p>
                                </div>
                            </div>
                            <RecipientStatusBadge status={r.status} />
                        </li>
                    ))}
                </ul>
            </section>
        </div>
    );
};

export default ClubEmailDetail;
