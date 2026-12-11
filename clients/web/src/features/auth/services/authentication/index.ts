/**
 * Auth flows the app calls. Wraps `authClient` and keeps the transport in the
 * loop: every response that may carry credentials goes through
 * `authTransport.onAuthenticated()`, and sign out calls `clear()`. With the
 * session transport both are no-ops; with JWT they store and drop tokens.
 */
import { authTransport } from "@/settings/api/auth-transport";
import { authClient } from "../../api/auth.client";
import { cookie } from "@/settings/storage/cookie";
import type {
  AppSession,
  AuthState,
  AuthUser,
  LoginRequest,
  PasswordResetConfirmRequest,
  ProviderSignupRequest,
  SignUpRequest,
  SocialProvider,
} from "../../types";

export type { AppSession, AuthState, AuthUser, SocialProvider };

/** @deprecated allauth's old session shape. Use `AppSession`. */
export type AuthSession = {
  status: number;
  data: { user: AuthUser | null; methods: string[] };
  meta: { is_authenticated: boolean };
};

const ANONYMOUS_STATE: AuthState = {
  authenticated: false,
  user: null,
  pending_stage: null,
  pending_signup: false,
  methods: [],
  flows: [],
};

export const ANONYMOUS_SESSION: AppSession = {
  success: true,
  message: "Session state.",
  data: ANONYMOUS_STATE,
};

function track<T>(response: T): T {
  authTransport.onAuthenticated(response);
  return response;
}

export class Authentication {
  private client = authClient;

  /** Never throws: a failed session lookup means "not signed in". */
  async check_session(): Promise<AppSession> {
    try {
      return await this.client.getSession();
    } catch {
      return ANONYMOUS_SESSION;
    }
  }

  async login(data: LoginRequest) {
    return track(await this.client.login(data));
  }

  async config() {
    return (await this.client.getConfig()).data;
  }

  async authenticate_two_factor(code: string) {
    return track(await this.client.authenticateTwoFactor(code));
  }

  async reauthenticate(password: string) {
    return this.client.reauthenticate(password);
  }

  async logout() {
    try {
      return await this.client.logout();
    } finally {
      authTransport.clear();
    }
  }

  async sign_up(data: SignUpRequest) {
    return this.client.signUp(data);
  }

  async confirm_email_code(code: string) {
    return track(await this.client.confirmEmailCode(code));
  }

  async resend_email_code() {
    return this.client.resendEmailCode();
  }

  async request_login_code(email: string) {
    return this.client.requestLoginCode(email);
  }

  async confirm_login_code(code: string) {
    return track(await this.client.confirmLoginCode(code));
  }

  async resend_login_code() {
    return this.client.resendLoginCode();
  }

  async request_password_reset(email: string) {
    return this.client.requestPasswordReset(email);
  }

  async verify_password_reset_code(code: string) {
    return this.client.verifyPasswordResetCode(code);
  }

  async confirm_password_reset(data: PasswordResetConfirmRequest) {
    return track(await this.client.confirmPasswordReset(data));
  }

  async provider_login(provider: SocialProvider, code: string) {
    return track(await this.client.providerLogin(provider, code));
  }

  async pending_provider_signup() {
    return this.client.getPendingProviderSignup();
  }

  async complete_provider_signup(data: ProviderSignupRequest) {
    return track(await this.client.completeProviderSignup(data));
  }

  /**
   * allauth's full-page redirect sign in. Kept so you can switch back to it;
   * the default Google button uses the popup + `provider_login` flow.
   */
  async submitSocialLogin(provider: SocialProvider) {
    let csrfToken = cookie.get("csrftoken");
    if (!csrfToken) {
      await this.client.getSession();
      csrfToken = cookie.get("csrftoken");
    }
    if (!csrfToken) throw new Error("Missing CSRF token: the session could not be initialised.");
    this.client.providerRedirect(provider, csrfToken);
  }
}

export const authentication = new Authentication();
