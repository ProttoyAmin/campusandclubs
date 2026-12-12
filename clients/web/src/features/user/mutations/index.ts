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
 *  useUpdateProfile(username)   -> useUpdateProfileMutation (done:
 *      features/user/components/profile/edit-profile-dialog.tsx)
 *  useRevokeSession()           -> useRevokeSessionMutation
 *  useRevokeOtherSessions()     -> useRevokeOtherSessionsMutation
 *      features/user/pages/private/profile-settings/account/sessions-page.tsx
 */
import type { PatchedUserUpdateRequest, UserEmail } from "@campus/api";
import type { ChangePasswordSchemaType } from "validation/auth";
import type { AppError } from "@/settings/app/error";
import type {
    ApiErrorBody as AllauthError,
    AppSession,
} from "@/features/auth/types";
import { clearUserCache } from "@/config/query-client";
import { authKeys } from "@/features/auth/queries/keys";
import {
    useFeatureMutation,
    type MutationOverrides,
} from "@/shared/query/define-mutation";
import { useQueryClient } from "@tanstack/react-query";
import { accounts } from "../services/account.service";
import type { UserEmailList } from "../api/user.client";
import { userKeys } from "../queries/keys";

type Err = AppError<AllauthError>;
type Data<F extends (...args: never[]) => unknown> = Awaited<ReturnType<F>>;

/* --------------------------------- emails -------------------------------- */

const emails = () => [userKeys.emails()];

export function useAddEmailMutation(
    overrides?: MutationOverrides<UserEmailList, Err, string>,
) {
    return useFeatureMutation(
        {
            mutationFn: (email: string) => accounts.add_email(email),
            invalidates: emails,
        },
        overrides,
    );
}

export function useDeleteEmailMutation(
    overrides?: MutationOverrides<UserEmailList, Err, string>,
) {
    return useFeatureMutation(
        {
            mutationFn: (email: string) => accounts.delete_email(email),
            invalidates: emails,
        },
        overrides,
    );
}

export function useChangePrimaryEmailMutation(
    overrides?: MutationOverrides<UserEmailList, Err, string>,
) {
    return useFeatureMutation(
        {
            mutationFn: (email: string) => accounts.change_primary_email(email),
            invalidates: emails,
        },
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
    overrides?: MutationOverrides<
        Data<typeof accounts.verify_email>,
        Err,
        string
    >,
) {
    return useFeatureMutation(
        {
            mutationFn: (code: string) => accounts.verify_email(code),
            invalidates: emails,
        },
        overrides,
    );
}

export function useResendEmailVerificationMutation(
    overrides?: MutationOverrides<
        Data<typeof accounts.resend_email_verification>,
        Err,
        string
    >,
) {
    return useFeatureMutation(
        {
            mutationFn: (email: string) => accounts.resend_email_verification(email),
        },
        overrides,
    );
}

/* -------------------------------- password ------------------------------- */

/**
 * Change or set the password. The backend signs this session out afterwards
 * (ACCOUNT_LOGOUT_ON_PASSWORD_CHANGE), so the returned state is written to
 * the session query; when it says "signed out" the user's cache is dropped.
 */
export function useChangePasswordMutation(
    overrides?: MutationOverrides<AppSession, Err, ChangePasswordSchemaType>,
) {
    const queryClient = useQueryClient();
    return useFeatureMutation(
        {
            // The service needs to know if the user has a usable password; it
            // reads that from THIS client's session, not from a global one.
            mutationFn: (data: ChangePasswordSchemaType) =>
                accounts.password_change(
                    data,
                    queryClient.getQueryData<AppSession>(authKeys.session),
                ),
            onSettledCache: (qc, session) => {
                if (!session.data.authenticated) clearUserCache(qc);
                qc.setQueryData(authKeys.session, session);
            },
        },
        overrides,
    );
}

/* -------------------------------- profile -------------------------------- */

/** Refreshes every user key (lists, profiles, me), since names/avatars show everywhere. */
export function useUpdateProfileMutation(
    overrides?: MutationOverrides<
        Data<typeof accounts.user.update>,
        AppError,
        PatchedUserUpdateRequest
    >,
) {
    return useFeatureMutation(
        {
            mutationFn: (data: PatchedUserUpdateRequest) =>
                accounts.user.update(data),
            invalidates: () => [userKeys.all()],
        },
        overrides,
    );
}

/**
 * Upload a new profile photo (accounts/me/avatar/). The avatar shows on
 * every user key and in the signed-in session, so both are refreshed.
 */
export function useUploadAvatarMutation(
    overrides?: MutationOverrides<
        Data<typeof accounts.user.upload_avatar>,
        AppError,
        File
    >,
) {
    return useFeatureMutation(
        {
            mutationFn: (file: File) => accounts.user.upload_avatar(file),
            invalidates: () => [userKeys.all(), authKeys.session],
        },
        overrides,
    );
}

/** Remove the profile photo. */
export function useRemoveAvatarMutation(
    overrides?: MutationOverrides<
        Data<typeof accounts.user.remove_avatar>,
        AppError,
        void
    >,
) {
    return useFeatureMutation(
        {
            mutationFn: () => accounts.user.remove_avatar(),
            invalidates: () => [userKeys.all(), authKeys.session],
        },
        overrides,
    );
}

/* -------------------------------- sessions ------------------------------- */

export function useRevokeSessionMutation(
    overrides?: MutationOverrides<
        Data<typeof accounts.user.revoke_session>,
        AppError,
        number
    >,
) {
    return useFeatureMutation(
        {
            mutationFn: (sessionId: number) =>
                accounts.user.revoke_session(sessionId),
            invalidates: () => [userKeys.sessions()],
        },
        overrides,
    );
}

export function useRevokeOtherSessionsMutation(
    overrides?: MutationOverrides<
        Data<typeof accounts.user.revoke_other_sessions>,
        AppError,
        void
    >,
) {
    return useFeatureMutation(
        {
            mutationFn: () => accounts.user.revoke_other_sessions(),
            invalidates: () => [userKeys.sessions()],
        },
        overrides,
    );
}

export * from "./settings";
