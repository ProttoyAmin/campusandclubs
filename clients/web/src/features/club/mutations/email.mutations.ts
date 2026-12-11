/** Emailing club members. */
import type { AppError } from "@/settings/app/error";
import type { APIError } from "@/shared/types/response";
import { useFeatureMutation, type MutationOverrides } from "@/shared/query/define-mutation";
import { club } from "../services/clubs";
import { clubKeys } from "../queries/keys";
import type { ClubEmailSendPayload } from "../types/email";

type Err = AppError<APIError>;
type SendResult = Awaited<ReturnType<typeof club.emails.send>>;

/** POST /communications/clubs/:slug/emails/. Resolves with `{ email, message }`. */
export function useSendClubEmailMutation(
    slug: string,
    overrides?: MutationOverrides<SendResult, Err, ClubEmailSendPayload>,
) {
    return useFeatureMutation(
        {
            mutationFn: (payload: ClubEmailSendPayload) => club.emails.send(slug, payload),
            // The new email is the detail view's data already; the list and
            // totals refetch. (Not the whole emails prefix: that would
            // refetch the open preview too.)
            onSettledCache: (queryClient, { email }) => {
                queryClient.setQueryData(clubKeys.email(slug, email.id), email);
            },
            invalidates: () => [[...clubKeys.emails(slug), "list"], clubKeys.emailStats(slug)],
        },
        overrides,
    );
}
