import type { AxiosInstance } from "axios";
import type {
  AuthenticatorSetup,
  BlockedProfile,
  ConnectedProvider,
  DeactivateAccountRequest,
  DeleteAccountRequest,
  PatchedPrivacySettingsRequest,
  PatchedUserPreferencesRequest,
  PrivacySettings,
  RecoveryCodes,
  TwoFactorStatus,
  UserPreferences,
} from "@campus/api";
import { BaseClient, body, endpoints, type ApiEnvelope } from "@/settings/api";
import type { AppSession } from "@/features/auth/types";

/** accounts/me/... paths for the settings pages. */
const url = {
  privacy: "me/privacy/",
  blocked: "me/privacy/blocked/",
  unblock: (userId: string) => `me/privacy/blocked/${userId}/`,
  preference: "me/preference/",
  twoFactor: "me/2fa/",
  authenticator: "me/2fa/authenticator/",
  recoveryCodes: "me/2fa/recovery-codes/",
  providers: "provider/manage/",
  deactivate: "me/deactivate/",
  delete: "me/delete/",
} as const;

/**
 * The signed-in user's settings: privacy, preferences, two-factor sign-in,
 * connected accounts, disabling and deleting the account.
 *
 * Every endpoint here is enveloped, so each method returns the payload
 * (`data`), except the two that change who is signed in, which return the
 * whole `AppSession` like the auth client does.
 */
export class AccountSettingsClient extends BaseClient<unknown, unknown> {
  constructor(client?: AxiosInstance) {
    super(endpoints.v1.account.base, client);
  }

  private path(p: string) {
    return this.endpoint + p;
  }

  /* -------------------------------- privacy ------------------------------- */

  getPrivacy() {
    return this.getPayload<PrivacySettings>(this.path(url.privacy));
  }

  updatePrivacy(data: PatchedPrivacySettingsRequest) {
    return this.patchPayload<PrivacySettings>(this.path(url.privacy), data);
  }

  getBlockedProfiles() {
    return this.getPayload<BlockedProfile[]>(this.path(url.blocked));
  }

  async unblock(userId: string) {
    const res = await this.client.delete<ApiEnvelope<BlockedProfile[]>>(this.path(url.unblock(userId)));
    return res.data.data;
  }

  /* ------------------------------ preferences ----------------------------- */

  getPreferences() {
    return this.getPayload<UserPreferences>(this.path(url.preference));
  }

  updatePreferences(data: PatchedUserPreferencesRequest) {
    return this.patchPayload<UserPreferences>(this.path(url.preference), data);
  }

  /* ------------------------------ two-factor ------------------------------ */

  getTwoFactorStatus() {
    return this.getPayload<TwoFactorStatus>(this.path(url.twoFactor));
  }

  /** A new secret + QR code. Needs a recent sign-in. */
  beginAuthenticator() {
    return this.getPayload<AuthenticatorSetup>(this.path(url.authenticator));
  }

  /** Turns two-factor on; answers with the backup codes. */
  activateAuthenticator(code: string) {
    return this.postPayload<RecoveryCodes>(this.path(url.authenticator), { code });
  }

  async deactivateAuthenticator() {
    const res = await this.client.delete<ApiEnvelope<TwoFactorStatus>>(this.path(url.authenticator));
    return res.data.data;
  }

  getRecoveryCodes() {
    return this.getPayload<RecoveryCodes>(this.path(url.recoveryCodes));
  }

  regenerateRecoveryCodes() {
    return this.postPayload<RecoveryCodes>(this.path(url.recoveryCodes));
  }

  /* --------------------------- connected accounts -------------------------- */

  getConnectedProviders() {
    return this.getPayload<ConnectedProvider[]>(this.path(url.providers));
  }

  /** Google auth-code (popup) flow, same as sign in. */
  connectProvider(provider: string, code: string) {
    return this.postPayload<ConnectedProvider[]>(this.path(url.providers), { provider, code });
  }

  async disconnectProvider(provider: string, uid: string) {
    const res = await this.client.delete<ApiEnvelope<ConnectedProvider[]>>(this.path(url.providers), {
      params: { provider, account: uid },
    });
    return res.data.data;
  }

  /* ------------------------------ the account ----------------------------- */

  deactivate(data: DeactivateAccountRequest) {
    return body(this.client.post<AppSession>(this.path(url.deactivate), data));
  }

  delete_account(data: DeleteAccountRequest & { password?: string }) {
    return body(this.client.post<AppSession>(this.path(url.delete), data));
  }
}

export const accountSettingsClient = new AccountSettingsClient();
