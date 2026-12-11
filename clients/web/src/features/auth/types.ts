/**
 * Shapes returned by the accounts auth API (`/api/v1/accounts/...`).
 *
 * Every auth view answers `{ success, message, data }`; sign in, code confirm,
 * password reset confirm, provider sign in and session all put an `AuthState`
 * in `data`, so the client always learns the next step the same way.
 *
 * Built on the generated types (@campus/api, from the backend's OpenAPI
 * schema); the frontend only narrows what the schema can't say (the stage
 * names, the flow shape).
 */
import type {
  AuthConfig as ApiAuthConfig,
  AuthState as ApiAuthState,
  CodeResent,
  EmailVerified,
  LoginCodeSent,
  PasswordResetSent,
  PendingProviderSignup as ApiPendingProviderSignup,
  ProviderSignupRequest as ApiProviderSignupRequest,
  SignupResponse,
  UserSession,
} from "@campus/api";

export type AuthUser = Omit<UserSession, "email"> & {
  email: string;
  /** Older allauth field; kept optional for existing readers. */
  display?: string;
};

/** allauth login stages the backend can leave pending. */
export type PendingStage =
  | "verify_email"
  | "login_by_code"
  | "mfa_authenticate"
  | (string & {});

export type AuthFlow = {
  id: string;
  providers?: Array<string | { id: string; name?: string }>;
  is_pending?: boolean;
};

export type AuthState = Omit<ApiAuthState, "user" | "pending_stage" | "flows"> & {
  user: AuthUser | null;
  pending_stage: PendingStage | null;
  flows: AuthFlow[];
};

export type ApiEnvelope<T> = {
  success: boolean;
  message: string;
  data: T;
};

/** What `GET session/` (and every auth step) returns. */
export type AppSession = ApiEnvelope<AuthState>;

/** Error body produced by core.exceptions.api_exception_handler. */
export type ApiErrorItem = { message: string; code: string; param?: string };
export type ApiErrorBody = { errors: ApiErrorItem[] };

/** A code was emailed. Durations are in seconds. Any of the code answers. */
export type CodeIssued = {
  code_expires_in: number | null;
  max_attempts?: number | null;
  resends_left?: number | null;
};
export type { CodeResent, LoginCodeSent, PasswordResetSent };

export type SignUpResult = SignupResponse;

export type EmailConfirmResult = EmailVerified;

export type SocialProvider = "google" | "facebook" | "github";

export type PendingProviderSignup = ApiPendingProviderSignup;

/** GET accounts/config/: login methods, providers (Google) and 2FA types. */
export type AuthConfig = ApiAuthConfig;

/* --------------------------------- inputs --------------------------------- */

export type LoginRequest = { login: string; password: string; remember?: boolean };

export type SignUpRequest = {
  username: string;
  email: string;
  password1: string;
  password2: string;
};

export type PasswordResetConfirmRequest = {
  code?: string;
  password1: string;
  password2: string;
};

export type ProviderSignupRequest = ApiProviderSignupRequest & { username: string };

/** The error code that means "confirm your password, then retry". */
export const REAUTHENTICATION_REQUIRED = "reauthentication_required";
