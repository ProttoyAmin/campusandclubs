import type { AppError } from "@/settings/app/error";
import type { APIError } from "@/shared/types/response";
import { useFeatureMutation, type MutationOverrides } from "@/shared/query/define-mutation";
import { club } from "../services/clubs";
import { clubKeys, externalKeys } from "../queries/keys";

type Err = AppError<APIError>;
type Data<F extends (...args: never[]) => unknown> = Awaited<ReturnType<F>>;

/** Create an invite link. Replaces `useClubInvites(id).createInvite`. */
export function useCreateInviteMutation(
    clubId: string,
    overrides?: MutationOverrides<Data<typeof club.createInvite>, Err, void>,
) {
    return useFeatureMutation(
        {
            mutationFn: () => club.createInvite(clubId),
            invalidates: () => [clubKeys.invites(clubId)],
        },
        overrides,
    );
}

/**
 * Accept an invite. Replaces both `useClubInvites(id).acceptInvite` and the
 * hook factory `useInvite(code).acceptInvite(clubId)`.
 */
export function useAcceptInviteMutation(
    clubId: string,
    overrides?: MutationOverrides<Data<typeof club.acceptInvite>, Err, string>,
) {
    return useFeatureMutation(
        {
            mutationFn: (inviteCode: string) => club.acceptInvite(clubId, inviteCode),
            invalidates: (_data, inviteCode) => [
                clubKeys.invites(clubId),
                clubKeys.invite(inviteCode),
                externalKeys.me(),
            ],
        },
        overrides,
    );
}

/** Revoke an invite. Replaces `useClubInvites(id).removeInvite`. */
export function useRemoveInviteMutation(
    clubId: string,
    overrides?: MutationOverrides<Data<typeof club.removeInvite>, Err, string>,
) {
    return useFeatureMutation(
        {
            mutationFn: (inviteCode: string) => club.removeInvite(clubId, inviteCode),
            invalidates: () => [clubKeys.invites(clubId)],
        },
        overrides,
    );
}
