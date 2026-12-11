/**
 * Settings writes: privacy, preferences, two-factor sign-in, connected
 * accounts, disabling and deleting the account.
 *
 * Two-factor changes and connecting accounts need a recent sign-in; wrap the
 * call in `useReauthentication().run(...)` (components/security) so a
 * `reauthentication_required` answer asks for the password and retries.
 */
import type {
  BlockedProfile,
  ConnectedProvider,
  DeactivateAccountRequest,
  PatchedPrivacySettingsRequest,
  PatchedUserPreferencesRequest,
  PrivacySettings,
  RecoveryCodes,
  TwoFactorStatus,
  UserPreferences,
} from "@campus/api";
import type { AppError } from "@/settings/app/error";
import type { ApiErrorBody, AppSession } from "@/features/auth/types";
import type { QueryClient } from "@tanstack/react-query";
import { clearUserCache } from "@/config/query-client";
import { authKeys } from "@/features/auth/queries/keys";
import { useFeatureMutation, type MutationOverrides } from "@/shared/query/define-mutation";
import { accountSettings } from "../services/settings.service";
import { userKeys } from "../queries/keys";

type Err = AppError<ApiErrorBody>;
type Overrides<TData, TVars> = MutationOverrides<TData, Err, TVars>;

/* --------------------------------- privacy -------------------------------- */

/** Any of is_private, show_active_status, message_request_choice, read_receipts. */
export function useUpdatePrivacyMutation(overrides?: Overrides<PrivacySettings, PatchedPrivacySettingsRequest>) {
  return useFeatureMutation(
    {
      mutationFn: (data: PatchedPrivacySettingsRequest) => accountSettings.update_privacy(data),
      onSettledCache: (qc, settings) => qc.setQueryData(userKeys.privacy(), settings),
      // is_private shows on the profile, read receipts in chat.
      invalidates: () => [userKeys.me()],
    },
    overrides,
  );
}

export function useUnblockMutation(overrides?: Overrides<BlockedProfile[], string>) {
  return useFeatureMutation(
    {
      mutationFn: (userId: string) => accountSettings.unblock(userId),
      onSettledCache: (qc, rows) => qc.setQueryData(userKeys.blocked(), rows),
      invalidates: () => [userKeys.all()],
    },
    overrides,
  );
}

/* ------------------------------- preferences ------------------------------ */

export function useUpdatePreferencesMutation(
  overrides?: Overrides<UserPreferences, PatchedUserPreferencesRequest>,
) {
  return useFeatureMutation(
    {
      mutationFn: (data: PatchedUserPreferencesRequest) => accountSettings.update_preferences(data),
      onSettledCache: (qc, prefs) => qc.setQueryData(userKeys.preferences(), prefs),
      invalidates: () => [userKeys.me()],
    },
    overrides,
  );
}

/* ------------------------------- two-factor ------------------------------- */

const twoFactor = () => [userKeys.twoFactor()];

export function useBeginAuthenticatorMutation(
  overrides?: Overrides<Awaited<ReturnType<typeof accountSettings.begin_authenticator>>, void>,
) {
  return useFeatureMutation({ mutationFn: () => accountSettings.begin_authenticator() }, overrides);
}

export function useActivateAuthenticatorMutation(overrides?: Overrides<RecoveryCodes, string>) {
  return useFeatureMutation(
    { mutationFn: (code: string) => accountSettings.activate_authenticator(code), invalidates: twoFactor },
    overrides,
  );
}

export function useDeactivateAuthenticatorMutation(overrides?: Overrides<TwoFactorStatus, void>) {
  return useFeatureMutation(
    {
      mutationFn: () => accountSettings.deactivate_authenticator(),
      onSettledCache: (qc, status) => qc.setQueryData(userKeys.twoFactor(), status),
    },
    overrides,
  );
}

/** Shows the unused backup codes (a read, but it needs a recent sign-in). */
export function useRecoveryCodesMutation(overrides?: Overrides<RecoveryCodes, void>) {
  return useFeatureMutation({ mutationFn: () => accountSettings.recovery_codes() }, overrides);
}

export function useRegenerateRecoveryCodesMutation(overrides?: Overrides<RecoveryCodes, void>) {
  return useFeatureMutation(
    { mutationFn: () => accountSettings.regenerate_recovery_codes(), invalidates: twoFactor },
    overrides,
  );
}

/* ---------------------------- connected accounts ---------------------------- */

export function useConnectProviderMutation(
  overrides?: Overrides<ConnectedProvider[], { provider: string; code: string }>,
) {
  return useFeatureMutation(
    {
      mutationFn: ({ provider, code }: { provider: string; code: string }) =>
        accountSettings.connect_provider(provider, code),
      onSettledCache: (qc, rows) => qc.setQueryData(userKeys.providers(), rows),
    },
    overrides,
  );
}

export function useDisconnectProviderMutation(
  overrides?: Overrides<ConnectedProvider[], { provider: string; uid: string }>,
) {
  return useFeatureMutation(
    {
      mutationFn: ({ provider, uid }: { provider: string; uid: string }) =>
        accountSettings.disconnect_provider(provider, uid),
      onSettledCache: (qc, rows) => qc.setQueryData(userKeys.providers(), rows),
    },
    overrides,
  );
}

/* ------------------------------- the account ------------------------------ */

/** Both sign out everywhere: drop this user's cache and store the signed-out state. */
function signedOut(qc: QueryClient, session: AppSession) {
  clearUserCache(qc);
  qc.setQueryData(authKeys.session, session);
}

export function useDeactivateAccountMutation(overrides?: Overrides<AppSession, DeactivateAccountRequest>) {
  return useFeatureMutation(
    {
      mutationFn: (data: DeactivateAccountRequest) => accountSettings.deactivate(data),
      onSettledCache: signedOut,
    },
    overrides,
  );
}

export function useDeleteAccountMutation(
  overrides?: Overrides<AppSession, { password?: string; confirm: string }>,
) {
  return useFeatureMutation(
    {
      mutationFn: (data: { password?: string; confirm: string }) => accountSettings.delete_account(data),
      onSettledCache: signedOut,
    },
    overrides,
  );
}
