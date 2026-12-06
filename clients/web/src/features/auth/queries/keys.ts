import { sessionKeys } from "./session";

/**
 * Auth query keys. Two session keys exist today:
 * - `session` (["auth", "session"]) is what useSession() reads and what
 *   the account service looks up.
 * - `legacySession` (["session"]) is what the QueryCache 401 handler in
 *   config/query-client writes. Nothing reads it via useSession(), so that
 *   handler currently has no visible effect; unify the two later.
 */
export const authKeys = {
    session: ["auth", "session"] as const,
    legacySession: sessionKeys.all,
};
