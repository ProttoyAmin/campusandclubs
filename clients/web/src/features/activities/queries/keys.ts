/** Activity (follow graph) query keys, matching ../hooks exactly. */
export const activityKeys = {
    /** prefix of every followers list */
    followersAll: () => ["followers"] as const,
    /** useConnections().listFollowers(userId) */
    followers: (userId: string) => ["followers", userId] as const,
    /** prefix of every following list */
    followingAll: () => ["following"] as const,
    /** useConnections().listFollowing(userId) */
    following: (userId: string) => ["following", userId] as const,
    /** useConnections().listRequests */
    requests: () => ["requests"] as const,
    /** useConnections().listBlockedUsers */
    blocked: () => ["blocked"] as const,
};

/** Keys owned by other features that follow actions affect. */
export const externalKeys = {
    /** useUser(username).user, which carries the follow status/counts. */
    user: (username: string) => ["users", username] as const,
    /** useNotifications (follow requests show up there). */
    notifications: () => ["notifications"] as const,
};
