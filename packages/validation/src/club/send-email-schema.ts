import { z } from "zod";

/** Limits the backend enforces (apps.communications ClubEmailSendSerializer). */
export const SEND_EMAIL_LIMITS = {
    subject: 200,
    body: 20_000,
    /** cc and bcc each */
    copies: 20,
} as const;

const addressList = (label: string) =>
    z
        .array(z.email(`Each ${label} must be a valid email address`))
        .max(SEND_EMAIL_LIMITS.copies, `At most ${SEND_EMAIL_LIMITS.copies} ${label} addresses`);

/**
 * The compose form. `to` holds recipient ids (club members' membership ids);
 * the sender is whoever is signed in, so it isn't a field.
 */
export const sendEmailSchema = z.object({
    to: z.array(z.string()).min(1, "Pick at least one recipient"),
    cc: addressList("cc"),
    bcc: addressList("bcc"),
    subject: z
        .string()
        .trim()
        .min(1, "Add a subject")
        .max(SEND_EMAIL_LIMITS.subject, `Keep the subject under ${SEND_EMAIL_LIMITS.subject} characters`),
    body: z
        .string()
        .trim()
        .min(1, "Write a message")
        .max(SEND_EMAIL_LIMITS.body, `Keep the message under ${SEND_EMAIL_LIMITS.body} characters`),
});

export type SendEmailInput = z.input<typeof sendEmailSchema>;
export type SendEmailOutput = z.output<typeof sendEmailSchema>;
