/** Club emails: POST /communications/clubs/:slug/emails/ and its preview. */

export type ClubEmailSendPayload = {
    subject: string;
    /** Plain text; the server escapes it and keeps line breaks. */
    body: string;
    /** Membership ids (Member.id). Leave out to email every active member. */
    member_ids?: string[];
    role_ids?: string[];
    /** Only members of these units (and the units under them). A unit lead
     * must send with their units. */
    unit_ids?: number[];
    cc?: string[];
    bcc?: string[];
};

export type ClubEmailPreviewPayload = Pick<ClubEmailSendPayload, "subject" | "body">;

/** The email as members would get it, rendered by the real template. */
export type RenderedClubEmail = {
    subject: string;
    html: string;
    text: string;
};

export type EmailRecipientStatus =
    | "pending" | "sending" | "sent" | "deferred" | "delivered" | "opened"
    | "clicked" | "bounced" | "complained" | "failed";

export type ClubEmailStatus = "pending" | "queued" | "sending" | "sent" | "partially_failed" | "failed";

/** Who sent or got an email. */
export type EmailPerson = { id: string; username: string; avatar: string | null };

/**
 * Delivery counts for an email (or a whole club). A copy counts in every step
 * it got through: an opened copy is also delivered and accepted.
 * Rates are 0..1, or null while there's nothing to divide by.
 */
export type EmailStats = {
    total: number;
    /** Not handed to the provider yet. */
    pending: number;
    /** The provider took it. */
    accepted: number;
    deferred: number;
    delivered: number;
    opened: number;
    clicked: number;
    bounced: number;
    complained: number;
    failed: number;
    /** Went out fine / finished (failed and bounced count against it). */
    success_rate: number | null;
    delivery_rate: number | null;
    open_rate: number | null;
    click_rate: number | null;
    bounce_rate: number | null;
};

export type ClubEmailRecipient = {
    id: number;
    user: EmailPerson | null;
    address: string;
    recipient_type: "to" | "cc" | "bcc";
    status: EmailRecipientStatus;
    attempts: number;
    last_error: string;
    sent_at: string | null;
    delivered_at: string | null;
    opened_at: string | null;
    clicked_at: string | null;
    bounced_at: string | null;
    complained_at: string | null;
    failed_at: string | null;
    updated_at: string | null;
};

/** A row of GET /communications/clubs/:slug/emails/. */
export type ClubEmailSummary = {
    id: string;
    /** With the "[Club]" prefix, as it reached inboxes. */
    subject: string;
    /** The subject as the sender typed it. */
    title: string;
    sender: EmailPerson | null;
    status: ClubEmailStatus;
    provider: string | null;
    created_at: string;
    updated_at: string;
    sent_at: string | null;
    stats: EmailStats;
};

/** GET /communications/clubs/:slug/emails/:id/ (and what a send answers with). */
export type ClubEmail = ClubEmailSummary & {
    /** The plain-text message as typed. */
    message: string;
    audience: Record<string, unknown>;
    recipients: ClubEmailRecipient[];
};

/** GET /communications/clubs/:slug/emails/stats/ */
export type ClubEmailTotals = {
    emails: number;
    emails_by_status: Partial<Record<ClubEmailStatus, number>>;
    last_sent_at: string | null;
    recipients: EmailStats;
};

export type ClubEmailListParams = {
    page?: number;
    page_size?: number;
    status?: ClubEmailStatus;
    /** Part of the subject. */
    search?: string;
};

/** The {success, message, data} envelope these endpoints answer with. */
export type Envelope<T> = { success: boolean; message: string; data: T };
