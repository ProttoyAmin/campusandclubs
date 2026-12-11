/** User query keys, matching the current useQuery calls in ../hooks exactly. */
export const userKeys = {
    /** useUsers; also the prefix of every per-user key below */
    all: () => ["users"] as const,
    /** useUser(username).user */
    detail: (username: string) => ["users", username] as const,
    /** useUser(username).posts / postsWithMedia (prefix) */
    posts: (username: string) => ["users", username, "posts"] as const,
    /** useMe */
    me: () => ["users", "me"] as const,
    /** useMeSessions */
    sessions: () => ["users", "me", "sessions"] as const,
    /** me/privacy/ (private profile, online status, messages, read receipts) */
    privacy: () => ["users", "me", "privacy"] as const,
    /** me/privacy/blocked/ */
    blocked: () => ["users", "me", "privacy", "blocked"] as const,
    /** me/preference/ */
    preferences: () => ["users", "me", "preferences"] as const,
    /** me/2fa/ */
    twoFactor: () => ["users", "me", "2fa"] as const,
    /** provider/manage/ (connected Google accounts) */
    providers: () => ["users", "me", "providers"] as const,
    /** useProfile().clubs */
    myClubs: () => ["me", "clubs"] as const,
    /** useEmails */
    emails: () => ["emails"] as const,
    /** useAffiliations */
    affiliations: () => ["affiliations"] as const,
    /** useFeed (user feature) */
    feed: () => ["feed"] as const,
};
