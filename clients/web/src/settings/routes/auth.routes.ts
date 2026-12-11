export const authRoutes = {
  public: {
    sign_in: "/auth/sign-in",
    sign_up: "/auth/sign-up",
    /** Sign in with an emailed code instead of the password. */
    login_code: "/auth/sign-in/code",
    forgot_password: "/auth/forgot-password",
    /** One code page for every emailed code; `:flow` is a `CodeFlow`. */
    verify_code: "/auth/verify/:flow",
    /** Second sign-in step when two-factor sign-in is on. */
    two_factor: "/auth/two-factor",
    /** Choose a new password, after the reset code was confirmed. */
    reset_password: "/auth/reset-password",
    social_callback: "/auth/callback",
    /** A provider account needs a username before the account exists. */
    provider_signup: "/auth/callback/signup",
  },
  private: {
    /** @deprecated Use `public.forgot_password`. */
    forgot_password: "/auth/forgot-password",
  },
} as const;
