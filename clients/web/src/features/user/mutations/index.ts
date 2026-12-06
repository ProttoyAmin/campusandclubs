/**
 * User feature: every write (account, email, profile, sessions) in one place.
 *
 * MIGRATION TRACK — old hook (still in ../hooks, still used) -> new hook -> callers
 *  useAccount().addEmail / deleteEmail / changePrimaryEmail /
 *    requestEmailVerification / verifyAccountEmail / resendVerification
 *                               -> use*EmailMutation (below)
 *      features/user/pages/private/profile-settings/account/email-page.tsx
 *      features/auth/pages/private/verify-email-otp.tsx
 *  useAccount().passwordChange  -> useChangePasswordMutation
 *      features/user/pages/private/profile-settings/account/passwords-page.tsx
 *  useProfile().updateProfile,
 *  useUpdateProfile(username)   -> useUpdateProfileMutation
 *      features/user/components/profile/edit-profile-dialog.tsx
 *      components/forms/user/profile-update.tsx
 *  useRevokeSession()           -> useRevokeSessionMutation
 *  useRevokeOtherSessions()     -> useRevokeOtherSessionsMutation
 *      features/user/pages/private/profile-settings/account/sessions-page.tsx
 */
import type { AxiosResponse } from "axios";
import type { PatchedUserProfileRequest, UserEmail } from "@campus/api";
import type { ChangePasswordSchemaType } from "validation/auth";
import type { AppError } from "@/settings/app/error";
import type { AllauthError } from "@/features/auth/api/auth.client";
import type { AppSession } from "@/features/auth/services/authentication";
import { authKeys } from "@/features/auth/queries/keys";
import { useFeatureMutation, type MutationOverrides } from "@/shared/query/define-mutation";
import { useQueryClient } from "@tanstack/react-query";
import { accounts } from "../services/account.service";
import type { UserEmailList } from "../api/user.client";
import { userKeys } from "../queries/keys";

type Err = AppError<AllauthError>;
type Data<F extends (...args: never[]) => unknown> = Awaited<ReturnType<F>>;

/* --------------------------------- emails -------------------------------- */

const emails = () => [userKeys.emails()];

export function useAddEmailMutation(overrides?: MutationOverrides<UserEmailList, Err, string>) {
    return useFeatureMutation(
        { mutationFn: (email: string) => accounts.add_email(email), invalidates: emails },
        overrides,
    );
}

export function useDeleteEmailMutation(overrides?: MutationOverrides<UserEmail[], Err, string>) {
    return useFeatureMutation(
        { mutationFn: (email: string) => accounts.delete_email(email), invalidates: emails },
        overrides,
    );
}

export function useChangePrimaryEmailMutation(overrides?: MutationOverrides<UserEmailList, Err, string>) {
    return useFeatureMutation(
        { mutationFn: (email: string) => accounts.change_primary_email(email), invalidates: emails },
        overrides,
    );
}

export function useRequestEmailVerificationMutation(
    overrides?: MutationOverrides<UserEmail, Err, string>,
) {
    return useFeatureMutation(
        {
            mutationFn: (email: string) => accounts.request_email_verification(email),
            invalidates: emails,
        },
        overrides,
    );
}

export function useVerifyAccountEmailMutation(
    overrides?: MutationOverrides<AxiosResponse<void>, Err, string>,
) {
    return useFeatureMutation(
        { mutationFn: (key: string) => accounts.verify_email(key), invalidates: emails },
        overrides,
    );
}

export function useResendEmailVerificationMutation(
    overrides?: MutationOverrides<AxiosResponse<void>, Err, void>,
) {
    return useFeatureMutation(
        { mutationFn: () => accounts.resend_email_verification(), invalidates: emails },
        overrides,
    );
}

/* -------------------------------- password ------------------------------- */

export function useChangePasswordMutation(
    overrides?: MutationOverrides<AppSession, Err, ChangePasswordSchemaType>,
) {
    const queryClient = useQueryClient();
    return useFeatureMutation(
        {
            // The service needs to know if the user has a usable password; it
            // reads that from THIS client's session, not from a global one.
            mutationFn: (data: ChangePasswordSchemaType) =>
                accounts.password_change(data, queryClient.getQueryData<AppSession>(authKeys.session)),
            invalidates: () => [authKeys.session],
        },
        overrides,
    );
}

/* -------------------------------- profile -------------------------------- */

/** Refreshes every user key (lists, profiles, me), since names/avatars show everywhere. */
export function useUpdateProfileMutation(
    overrides?: MutationOverrides<Data<typeof accounts.user.update>, AppError, PatchedUserProfileRequest>,
) {
    return useFeatureMutation(
        {
            mutationFn: (data: PatchedUserProfileRequest) => accounts.user.update(data),
            invalidates: () => [userKeys.all()],
        },
        overrides,
    );
}

/* -------------------------------- sessions ------------------------------- */

export function useRevokeSessionMutation(
    overrides?: MutationOverrides<Data<typeof accounts.user.revoke_session>, AppError, string>,
) {
    return useFeatureMutation(
        {
            mutationFn: (sessionId: string) => accounts.user.revoke_session(sessionId),
            invalidates: () => [userKeys.sessions()],
        },
        overrides,
    );
}

export function useRevokeOtherSessionsMutation(
    overrides?: MutationOverrides<Data<typeof accounts.user.revoke_other_sessions>, AppError, void>,
) {
    return useFeatureMutation(
        {
            mutationFn: () => accounts.user.revoke_other_sessions(),
            invalidates: () => [userKeys.sessions()],
        },
        overrides,
    );
}
