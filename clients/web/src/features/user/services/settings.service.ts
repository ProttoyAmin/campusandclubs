import type {
  DeactivateAccountRequest,
  PatchedPrivacySettingsRequest,
  PatchedUserPreferencesRequest,
} from "@campus/api";
import { authTransport } from "@/settings/api/auth-transport";
import { accountSettingsClient } from "../api/account-settings.client";

/** Settings pages: privacy, preferences, two-factor, connected accounts, the account itself. */
class AccountSettingsService {
  private client = accountSettingsClient;

  /* privacy */
  privacy = () => this.client.getPrivacy();
  update_privacy = (data: PatchedPrivacySettingsRequest) => this.client.updatePrivacy(data);
  blocked_profiles = () => this.client.getBlockedProfiles();
  unblock = (userId: string) => this.client.unblock(userId);

  /* preferences */
  preferences = () => this.client.getPreferences();
  update_preferences = (data: PatchedUserPreferencesRequest) => this.client.updatePreferences(data);

  /* two-factor */
  two_factor_status = () => this.client.getTwoFactorStatus();
  begin_authenticator = () => this.client.beginAuthenticator();
  activate_authenticator = (code: string) => this.client.activateAuthenticator(code);
  deactivate_authenticator = () => this.client.deactivateAuthenticator();
  recovery_codes = () => this.client.getRecoveryCodes();
  regenerate_recovery_codes = () => this.client.regenerateRecoveryCodes();

  /* connected accounts */
  connected_providers = () => this.client.getConnectedProviders();
  connect_provider = (provider: string, code: string) => this.client.connectProvider(provider, code);
  disconnect_provider = (provider: string, uid: string) => this.client.disconnectProvider(provider, uid);

  /* the account: both sign out everywhere */
  async deactivate(data: DeactivateAccountRequest) {
    const session = await this.client.deactivate(data);
    authTransport.clear();
    return session;
  }

  async delete_account(data: { password?: string; confirm: string }) {
    const session = await this.client.delete_account(data);
    authTransport.clear();
    return session;
  }
}

export const accountSettings = new AccountSettingsService();
