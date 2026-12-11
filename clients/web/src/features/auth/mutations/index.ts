/**
 * Auth feature: every write in one place.
 *
 * Any step that can sign someone in writes its `AuthState` straight into the
 * session query (no refetch round trip), and clears the previous user's cache
 * first when the answer is "signed in": the next user never sees data the
 * previous one loaded in this tab.
 */
import { useQuery, type QueryClient } from "@tanstack/react-query";
import type { AppError } from "@/settings/app/error";
import { clearUserCache } from "@/config/query-client";
import { useFeatureMutation, type MutationOverrides } from "@/shared/query/define-mutation";
import { authentication, ANONYMOUS_SESSION } from "../services/authentication";
import { authKeys } from "../queries/keys";
import type {
  ApiErrorBody,
  AppSession,
  LoginRequest,
  PasswordResetConfirmRequest,
  ProviderSignupRequest,
  SignUpRequest,
  SocialProvider,
} from "../types";

export type AuthError = AppError<ApiErrorBody>;
type Data<F extends (...args: never[]) => unknown> = Awaited<ReturnType<F>>;
type Overrides<TData, TVars> = MutationOverrides<TData, AuthError, TVars>;

/** Put an auth answer in the cache; wipe the old user's data if it signed someone in. */
export function applySession(queryClient: QueryClient, session: AppSession) {
  if (session.data.authenticated) clearUserCache(queryClient);
  queryClient.setQueryData(authKeys.session, session);
}

/* --------------------------------- session -------------------------------- */

export function useLoginMutation(overrides?: Overrides<AppSession, LoginRequest>) {
  return useFeatureMutation(
    {
      mutationFn: (data: LoginRequest) => authentication.login(data),
      onSettledCache: (qc, session) => applySession(qc, session),
    },
    overrides,
  );
}

export function useLogoutMutation(overrides?: Overrides<AppSession, void>) {
  return useFeatureMutation(
    {
      mutationFn: () => authentication.logout(),
      onSettledCache: (qc) => {
        clearUserCache(qc);
        qc.setQueryData(authKeys.session, ANONYMOUS_SESSION);
      },
    },
    overrides,
  );
}

/* ------------------------------- two-factor ------------------------------- */

/** The code asked after the password when two-factor sign-in is on. */
export function useTwoFactorAuthenticateMutation(overrides?: Overrides<AppSession, string>) {
  return useFeatureMutation(
    {
      mutationFn: (code: string) => authentication.authenticate_two_factor(code),
      onSettledCache: (qc, session) => applySession(qc, session),
    },
    overrides,
  );
}

/** Confirm the password; the session then counts as recently signed in (5 minutes). */
export function useReauthenticateMutation(overrides?: Overrides<AppSession, string>) {
  return useFeatureMutation(
    { mutationFn: (password: string) => authentication.reauthenticate(password) },
    overrides,
  );
}

/** Sign-in options: login methods, providers that can be connected, 2FA types. */
export function useAuthConfig() {
  return useQuery({
    queryKey: authKeys.config,
    queryFn: () => authentication.config(),
    staleTime: 60 * 60 * 1000,
  });
}

/* --------------------------------- sign up -------------------------------- */

export function useSignUpMutation(overrides?: Overrides<Data<typeof authentication.sign_up>, SignUpRequest>) {
  return useFeatureMutation({ mutationFn: (data: SignUpRequest) => authentication.sign_up(data) }, overrides);
}

export function useConfirmEmailCodeMutation(
  overrides?: Overrides<Data<typeof authentication.confirm_email_code>, string>,
) {
  return useFeatureMutation(
    {
      mutationFn: (code: string) => authentication.confirm_email_code(code),
      onSettledCache: (qc, res) => {
        if (res.data.authenticated) clearUserCache(qc);
      },
      invalidates: () => [authKeys.session],
    },
    overrides,
  );
}

export function useResendEmailCodeMutation(
  overrides?: Overrides<Data<typeof authentication.resend_email_code>, void>,
) {
  return useFeatureMutation({ mutationFn: () => authentication.resend_email_code() }, overrides);
}

/* ----------------------------- sign in by code ---------------------------- */

export function useRequestLoginCodeMutation(
  overrides?: Overrides<Data<typeof authentication.request_login_code>, string>,
) {
  return useFeatureMutation(
    {
      mutationFn: (email: string) => authentication.request_login_code(email),
      invalidates: () => [authKeys.session],
    },
    overrides,
  );
}

export function useConfirmLoginCodeMutation(overrides?: Overrides<AppSession, string>) {
  return useFeatureMutation(
    {
      mutationFn: (code: string) => authentication.confirm_login_code(code),
      onSettledCache: (qc, session) => applySession(qc, session),
    },
    overrides,
  );
}

export function useResendLoginCodeMutation(
  overrides?: Overrides<Data<typeof authentication.resend_login_code>, void>,
) {
  return useFeatureMutation({ mutationFn: () => authentication.resend_login_code() }, overrides);
}

/* ----------------------------- password reset ----------------------------- */

export function useRequestPasswordResetMutation(
  overrides?: Overrides<Data<typeof authentication.request_password_reset>, string>,
) {
  return useFeatureMutation(
    { mutationFn: (email: string) => authentication.request_password_reset(email) },
    overrides,
  );
}

export function useVerifyPasswordResetCodeMutation(
  overrides?: Overrides<Data<typeof authentication.verify_password_reset_code>, string>,
) {
  return useFeatureMutation(
    { mutationFn: (code: string) => authentication.verify_password_reset_code(code) },
    overrides,
  );
}

export function useConfirmPasswordResetMutation(overrides?: Overrides<AppSession, PasswordResetConfirmRequest>) {
  return useFeatureMutation(
    {
      mutationFn: (data: PasswordResetConfirmRequest) => authentication.confirm_password_reset(data),
      onSettledCache: (qc, session) => applySession(qc, session),
    },
    overrides,
  );
}

/* -------------------------------- providers ------------------------------- */

export function useProviderLoginMutation(
  overrides?: Overrides<AppSession, { provider: SocialProvider; code: string }>,
) {
  return useFeatureMutation(
    {
      mutationFn: ({ provider, code }: { provider: SocialProvider; code: string }) =>
        authentication.provider_login(provider, code),
      onSettledCache: (qc, session) => applySession(qc, session),
    },
    overrides,
  );
}

export function usePendingProviderSignup(enabled = true) {
  return useQuery({
    queryKey: [...authKeys.session, "provider-signup"],
    queryFn: () => authentication.pending_provider_signup(),
    enabled,
    retry: false,
    staleTime: 0,
  });
}

export function useCompleteProviderSignupMutation(overrides?: Overrides<AppSession, ProviderSignupRequest>) {
  return useFeatureMutation(
    {
      mutationFn: (data: ProviderSignupRequest) => authentication.complete_provider_signup(data),
      onSettledCache: (qc, session) => applySession(qc, session),
    },
    overrides,
  );
}

/** allauth full-page redirect; the session changes on the callback page. */
export function useSocialLoginMutation(overrides?: Overrides<void, SocialProvider>) {
  return useFeatureMutation(
    { mutationFn: (provider: SocialProvider) => authentication.submitSocialLogin(provider) },
    overrides,
  );
}
