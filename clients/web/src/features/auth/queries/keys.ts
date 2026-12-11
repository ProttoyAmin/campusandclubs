/** Auth query keys. There is one session key for the whole app. */
export const authKeys = {
    session: ["auth", "session"] as const,
    /** GET accounts/config/ (login methods, providers, 2FA types). */
    config: ["auth", "config"] as const,
    /** @deprecated Same key as `session`; kept for old imports. */
    legacySession: ["auth", "session"] as const,
};
