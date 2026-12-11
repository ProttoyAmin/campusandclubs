import type { AxiosError, AxiosInstance } from "axios";
import { api } from "@/settings/api";
import { config } from "@/settings/app";
import { routes } from "@/settings/routes";
import { AppError } from "@/settings/app/error";
import { authEndpoints as url } from "./endpoints";
import type {
  ApiEnvelope,
  ApiErrorBody,
  AppSession,
  AuthConfig,
  CodeIssued,
  EmailConfirmResult,
  LoginRequest,
  PasswordResetConfirmRequest,
  PendingProviderSignup,
  ProviderSignupRequest,
  SignUpRequest,
  SignUpResult,
  SocialProvider,
} from "../types";

/** @deprecated Use `ApiErrorBody` from `features/auth/types`. Same shape. */
export type AllauthError = ApiErrorBody;
/** @deprecated Use `ApiErrorBody`. */
export type SignUpError = ApiErrorBody;
export type { LoginRequest, SignUpRequest };

/**
 * Thin HTTP layer over the accounts auth endpoints. Returns response bodies;
 * errors are `AppError<ApiErrorBody>`. Credentials (cookie or bearer) are
 * handled by the transport installed on the axios client.
 */
export class AuthClient {
  private client: AxiosInstance = api.v1.auth;

  private async post<T>(path: string, body?: unknown): Promise<T> {
    try {
      const res = await this.client.post<T>(path, body ?? {});
      return res.data;
    } catch (err) {
      throw new AppError(err as AxiosError<ApiErrorBody>);
    }
  }

  private async get<T>(path: string): Promise<T> {
    try {
      const res = await this.client.get<T>(path);
      return res.data;
    } catch (err) {
      throw new AppError(err as AxiosError<ApiErrorBody>);
    }
  }

  /* -------------------------------- session ------------------------------- */

  getSession() {
    return this.get<AppSession>(url.session);
  }

  async logout(): Promise<AppSession> {
    try {
      const res = await this.client.delete<AppSession>(url.session);
      return res.data;
    } catch (err) {
      throw new AppError(err as AxiosError<ApiErrorBody>);
    }
  }

  getConfig() {
    return this.get<ApiEnvelope<AuthConfig>>(url.config);
  }

  /* ------------------------------- password ------------------------------- */

  login(data: LoginRequest) {
    return this.post<AppSession>(url.login, { remember: true, ...data });
  }

  /* ------------------------------ two-factor ------------------------------ */

  /** The second sign-in step (`pending_stage` "mfa_authenticate"): app code or backup code. */
  authenticateTwoFactor(code: string) {
    return this.post<AppSession>(url.twoFactorAuthenticate, { code });
  }

  /** Confirm the password before a sensitive change (after a `reauthentication_required` error). */
  reauthenticate(password: string) {
    return this.post<AppSession>(url.reauthenticate, { password });
  }

  /* -------------------------------- sign up ------------------------------- */

  signUp(data: SignUpRequest) {
    return this.post<ApiEnvelope<SignUpResult>>(url.signup, data);
  }

  confirmEmailCode(code: string) {
    return this.post<ApiEnvelope<EmailConfirmResult>>(url.emailVerify, { code });
  }

  resendEmailCode() {
    return this.post<ApiEnvelope<CodeIssued>>(url.emailVerifyResend);
  }

  /* ---------------------------- sign in by code --------------------------- */

  requestLoginCode(email: string) {
    return this.post<ApiEnvelope<CodeIssued & { pending_stage: string }>>(url.loginCodeRequest, { email });
  }

  confirmLoginCode(code: string) {
    return this.post<AppSession>(url.loginCodeConfirm, { code });
  }

  resendLoginCode() {
    return this.post<ApiEnvelope<CodeIssued>>(url.loginCodeResend);
  }

  /* ---------------------------- password reset ---------------------------- */

  requestPasswordReset(email: string) {
    return this.post<ApiEnvelope<CodeIssued>>(url.passwordResetRequest, { email });
  }

  verifyPasswordResetCode(code: string) {
    return this.post<ApiEnvelope<{ code_confirmed: boolean }>>(url.passwordResetVerify, { code });
  }

  confirmPasswordReset(data: PasswordResetConfirmRequest) {
    return this.post<AppSession>(url.passwordResetConfirm, data);
  }

  /* ------------------------------- providers ------------------------------ */

  /** Google auth-code flow: the backend swaps the code for an id_token. */
  providerLogin(provider: SocialProvider, code: string) {
    return this.post<AppSession>(url.providerLogin, { provider, code });
  }

  getPendingProviderSignup() {
    return this.get<ApiEnvelope<PendingProviderSignup>>(url.providerSignup);
  }

  completeProviderSignup(data: ProviderSignupRequest) {
    return this.post<AppSession>(url.providerSignup, data);
  }

  /**
   * allauth's full-page redirect flow (kept as a fallback to the popup flow).
   * Needs allauth's headless URLs mounted; posts a real form so the browser
   * follows the provider redirect.
   */
  providerRedirect(provider: SocialProvider, csrfToken: string) {
    const form = document.createElement("form");
    form.method = "POST";
    form.action = config.api.url("v1", config.api.endpoints.v1.allauth.providerRedirect, "browser");
    form.style.display = "none";
    const fields: Record<string, string> = {
      provider,
      process: "login",
      callback_url: `${config.app.origin}${routes.auth.public.social_callback}`,
      csrfmiddlewaretoken: csrfToken,
    };
    for (const [name, value] of Object.entries(fields)) {
      const input = document.createElement("input");
      input.type = "hidden";
      input.name = name;
      input.value = value;
      form.appendChild(input);
    }
    document.body.appendChild(form);
    form.submit();
  }
}

export const authClient = new AuthClient();
