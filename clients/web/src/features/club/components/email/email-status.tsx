/** Small shared bits for the club email pages: status badges, rates, dates. */
import { Badge } from "design/components/ui/badge";
import type { ClubEmailStatus, EmailRecipientStatus, EmailStats } from "@/features/club/types/email";

type BadgeVariant = "default" | "secondary" | "destructive" | "outline";

const EMAIL_STATUS: Record<ClubEmailStatus, { label: string; variant: BadgeVariant }> = {
    pending: { label: "Pending", variant: "outline" },
    queued: { label: "Queued", variant: "outline" },
    sending: { label: "Sending", variant: "secondary" },
    sent: { label: "Sent", variant: "default" },
    partially_failed: { label: "Partly failed", variant: "destructive" },
    failed: { label: "Failed", variant: "destructive" },
};

const RECIPIENT_STATUS: Record<EmailRecipientStatus, { label: string; variant: BadgeVariant }> = {
    pending: { label: "Pending", variant: "outline" },
    sending: { label: "Sending", variant: "outline" },
    sent: { label: "Sent", variant: "secondary" },
    deferred: { label: "Deferred", variant: "outline" },
    delivered: { label: "Delivered", variant: "default" },
    opened: { label: "Opened", variant: "default" },
    clicked: { label: "Clicked", variant: "default" },
    bounced: { label: "Bounced", variant: "destructive" },
    complained: { label: "Spam", variant: "destructive" },
    failed: { label: "Failed", variant: "destructive" },
};

export const EMAIL_STATUS_OPTIONS = Object.entries(EMAIL_STATUS).map(([value, { label }]) => ({
    value: value as ClubEmailStatus,
    label,
}));

export const EmailStatusBadge = ({ status }: { status: ClubEmailStatus }) => {
    const s = EMAIL_STATUS[status] ?? { label: status, variant: "outline" as const };
    return <Badge variant={s.variant}>{s.label}</Badge>;
};

export const RecipientStatusBadge = ({ status }: { status: EmailRecipientStatus }) => {
    const s = RECIPIENT_STATUS[status] ?? { label: status, variant: "outline" as const };
    return <Badge variant={s.variant}>{s.label}</Badge>;
};

/** 0.8312 -> "83%"; null -> "–". */
export const formatRate = (rate: number | null | undefined) =>
    rate == null ? "–" : `${Math.round(rate * 100)}%`;

export const formatDateTime = (iso: string | null | undefined) =>
    iso ? new Date(iso).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" }) : "–";

/** The one-line summary under an email in the list. */
export const statsLine = (stats: EmailStats) => {
    const parts = [`${stats.accepted}/${stats.total} sent`];
    if (stats.delivered) parts.push(`${stats.delivered} delivered`);
    if (stats.opened) parts.push(`${stats.opened} opened`);
    if (stats.pending) parts.push(`${stats.pending} pending`);
    const problems = stats.failed + stats.bounced;
    if (problems) parts.push(`${problems} failed`);
    return parts.join(" · ");
};
