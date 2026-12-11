/**
 * Every auth URL the web app calls, relative to `/api/v1/`. They map 1:1 to
 * backend/api/apps/accounts/urls/auth.py. Nothing here talks to allauth's own
 * `_allauth/` endpoints.
 */
const base = "accounts/";

export const authEndpoints = {
  csrf: `${base}csrf/`,
  session: `${base}session/`,

  login: `${base}login/`,
  signup: `${base}signup/`,

  emailVerify: `${base}email/verify/`,
  emailVerifyResend: `${base}email/verify/resend/`,

  loginCodeRequest: `${base}code/request/`,
  loginCodeConfirm: `${base}code/confirm/`,
  loginCodeResend: `${base}code/resend/`,

  passwordResetRequest: `${base}reset-password/`,
  passwordResetVerify: `${base}reset-password/verify/`,
  passwordResetConfirm: `${base}reset-password/confirm/`,

  twoFactorAuthenticate: `${base}2fa/authenticate/`,
  reauthenticate: `${base}reauthenticate/`,
  config: `${base}config/`,

  providerLogin: `${base}provider/login/`,
  providerSignup: `${base}provider/signup/`,
} as const;
