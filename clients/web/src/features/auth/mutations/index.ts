/**
 * Auth feature: every write in one place.
 *
 * Sign-in and sign-out change WHO the browser cache belongs to, so those hooks
 * call `clearUserCache()` before anything else: the next user never sees data
 * the previous user loaded in this tab.
 *
 * MIGRATION TRACK — old hook (still in ../hooks, still used) -> new hook -> callers
 *  useAuth().login                -> useLoginMutation
 *      features/auth/pages/public/sign-in.tsx
 *  useAuth().logout               -> useLogoutMutation
 *      features/auth/components/logout-dialog.tsx
 *  useAuth().signUp               -> useSignUpMutation
 *      features/auth/pages/public/sign-up.tsx
 *  useAuth().verifyEmail          -> useVerifyEmailMutation
 *      features/auth/pages/private/verify-email.tsx
 *  useAuth().forgotPassword       -> useForgotPasswordMutation
 *      features/auth/pages/private/forgot-password.tsx
 *  useAuth().resetPassword        -> useResetPasswordMutation
 *      features/auth/pages/private/reset-password.tsx
 *  useAuth().resetPasswordVerify  -> useResetPasswordVerifyMutation
 *      features/auth/pages/public/verify-password-reset-otp.tsx
 *  useProviderLogin()             -> useProviderLoginMutation   (no caller found)
 *  useSocials().socialLogin       -> useSocialLoginMutation
 *      features/auth/components/forms/sign-in.tsx, sign-up-form.tsx
 */
import type { AxiosResponse } from "axios";
import type { AccountsAuthJwtRefreshCreateResponse, RegisterRequestWritable } from "@campus/api";
import type { AppError } from "@/settings/app/error";
import { clearUserCache } from "@/config/query-client";
import { useFeatureMutation, type MutationOverrides } from "@/shared/query/define-mutation";
import { authentication, type SocialProvider } from "../services/authentication";
import type {
    AllauthError,
    LoginRequest,
    ResetPasswordRequestResponse,
    SignUpError,
    SignUpResponse,
} from "../api/auth.client";
import { authKeys } from "../queries/keys";

type Err = AppError<AllauthError>;
type Data<F extends (...args: never[]) => unknown> = Awaited<ReturnType<F>>;

/** Sign in. Clears the previous user's cache, then refetches the session. */
export function useLoginMutation(
    overrides?: MutationOverrides<AxiosResponse<AccountsAuthJwtRefreshCreateResponse>, Err, LoginRequest>,
) {
    return useFeatureMutation(
        {
            mutationFn: (data: LoginRequest) => authentication.login(data),
            onSettledCache: (queryClient) => clearUserCache(queryClient),
            invalidates: () => [authKeys.session],
        },
        overrides,
    );
}

/** Sign out. Drops every cached query, then marks the visitor anonymous. */
export function useLogoutMutation(overrides?: MutationOverrides<void, Err, void>) {
    return useFeatureMutation(
        {
            mutationFn: async () => {
                await authentication.logout();
            },
            onSettledCache: (queryClient) => {
                clearUserCache(queryClient);
                queryClient.setQueryData(authKeys.session, false);
            },
            invalidates: () => [authKeys.session],
        },
        overrides,
    );
}

/** Google auth-code sign in. Same cache rules as useLoginMutation. */
export function useProviderLoginMutation(
    overrides?: MutationOverrides<Data<typeof authentication.provider_login_by_code>, Err, string>,
) {
    return useFeatureMutation(
        {
            mutationFn: (code: string) => authentication.provider_login_by_code(code),
            onSettledCache: (queryClient) => clearUserCache(queryClient),
            invalidates: () => [authKeys.session],
        },
        overrides,
    );
}

/** Starts the provider redirect; the session changes on the callback page, not here. */
export function useSocialLoginMutation(
    overrides?: MutationOverrides<Data<typeof authentication.submitSocialLogin>, Err, SocialProvider>,
) {
    return useFeatureMutation(
        { mutationFn: (provider: SocialProvider) => authentication.submitSocialLogin(provider) },
        overrides,
    );
}

export function useSignUpMutation(
    overrides?: MutationOverrides<AxiosResponse<SignUpResponse>, AppError<SignUpError>, RegisterRequestWritable>,
) {
    return useFeatureMutation(
        { mutationFn: (data: RegisterRequestWritable) => authentication.sign_up(data) },
        overrides,
    );
}

export function useVerifyEmailMutation(
    overrides?: MutationOverrides<AxiosResponse<void>, Err, string>,
) {
    return useFeatureMutation(
        {
            mutationFn: (key: string) => authentication.verify_email(key),
            invalidates: () => [authKeys.session],
        },
        overrides,
    );
}

export function useForgotPasswordMutation(
    overrides?: MutationOverrides<ResetPasswordRequestResponse, Err, string>,
) {
    return useFeatureMutation(
        {
            mutationFn: (email: string) => authentication.request_password_reset(email),
            invalidates: () => [authKeys.session],
        },
        overrides,
    );
}

type ResetVars = { key: string; new_password: string };

export function useResetPasswordMutation(overrides?: MutationOverrides<AxiosResponse, Err, ResetVars>) {
    return useFeatureMutation(
        {
            mutationFn: ({ key, new_password }: ResetVars) =>
                authentication.reset_password(key, new_password),
            invalidates: () => [authKeys.session],
        },
        overrides,
    );
}

export function useResetPasswordVerifyMutation(
    overrides?: MutationOverrides<AxiosResponse, Err, { code: string }>,
) {
    return useFeatureMutation(
        {
            mutationFn: ({ code }: { code: string }) => authentication.reset_password_verify(code),
            invalidates: () => [authKeys.session],
        },
        overrides,
    );
}
