import { keepPreviousData, useQuery } from "@tanstack/react-query";
import type { AppError } from "@/settings/app/error";
import { useDebouncedValue } from "@/shared/hooks/use-debounced";
import { club } from "../services/clubs";
import { clubKeys } from "../queries/keys";
import type { Paginated } from "../types/admin";
import type {
    ClubEmail,
    ClubEmailListParams,
    ClubEmailPreviewPayload,
    ClubEmailStatus,
    ClubEmailSummary,
    ClubEmailTotals,
} from "../types/email";

/** While an email is still going out, its counts change: poll until it's done. */
const IN_FLIGHT: ReadonlySet<ClubEmailStatus> = new Set(["pending", "queued", "sending"]);
const POLL_MS = 5_000;
export const isEmailInFlight = (email: Pick<ClubEmailSummary, "status">) => IN_FLIGHT.has(email.status);

/**
 * Emails the club sent, newest first, with delivery stats. Admins get every
 * email; a member with only "Send emails" gets the ones they sent.
 * Keeps the previous page on screen while the next loads (`isPlaceholderData`).
 */
export const useClubEmails = (slug: string | undefined, params: ClubEmailListParams = {}) =>
    useQuery<Paginated<ClubEmailSummary>, AppError>({
        queryKey: clubKeys.emailList(slug ?? "", params),
        queryFn: () => club.emails.list(slug!, params),
        enabled: Boolean(slug),
        placeholderData: keepPreviousData,
        refetchInterval: (query) =>
            query.state.data?.results.some(isEmailInFlight) ? POLL_MS : false,
    });

/** One email with every recipient. `emailId` undefined = idle. */
export const useClubEmail = (slug: string | undefined, emailId: string | undefined) =>
    useQuery<ClubEmail, AppError>({
        queryKey: clubKeys.email(slug ?? "", emailId ?? ""),
        queryFn: () => club.emails.detail(slug!, emailId!),
        enabled: Boolean(slug && emailId),
        refetchInterval: (query) =>
            query.state.data && isEmailInFlight(query.state.data) ? POLL_MS : false,
    });

/** Totals across the emails the viewer can see. */
export const useClubEmailStats = (slug: string | undefined) =>
    useQuery<ClubEmailTotals, AppError>({
        queryKey: clubKeys.emailStats(slug ?? ""),
        queryFn: () => club.emails.stats(slug!),
        enabled: Boolean(slug),
    });

/**
 * The draft rendered by the real email template, refreshed `delay` ms after
 * the last keystroke. Keeps showing the previous render while the next one
 * loads (`isFetching` tells you it's refreshing).
 */
export function useClubEmailPreview(
    slug: string | undefined,
    draft: ClubEmailPreviewPayload,
    { enabled = true, delay = 400 }: { enabled?: boolean; delay?: number } = {},
) {
    const debounced = useDebouncedValue(draft, delay);
    return useQuery({
        queryKey: clubKeys.emailPreview(slug ?? "", debounced.subject, debounced.body),
        queryFn: ({ signal }) => club.emails.preview(slug!, debounced, signal),
        enabled: enabled && Boolean(slug),
        placeholderData: keepPreviousData,
        staleTime: Infinity,
        retry: false,
    }) as ReturnType<typeof useQuery<Awaited<ReturnType<typeof club.emails.preview>>, AppError>>;
}
