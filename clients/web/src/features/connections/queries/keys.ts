/** Query keys for connections. `all()` is the prefix of every key here. */
export const connectionKeys = {
  all: () => ["connections"] as const,
  relationship: (userId: string) => ["connections", "relationship", userId] as const,
  /** prefix of every people list of one user */
  lists: (userId: string) => ["connections", "lists", userId] as const,
  followers: (userId: string, search = "") => ["connections", "lists", userId, "followers", search] as const,
  following: (userId: string, search = "") => ["connections", "lists", userId, "following", search] as const,
  mutual: (userId: string) => ["connections", "lists", userId, "mutual"] as const,
  suggestions: () => ["connections", "suggestions"] as const,
  /** prefix of both request lists */
  requests: () => ["connections", "requests"] as const,
  received: () => ["connections", "requests", "received"] as const,
  sent: () => ["connections", "requests", "sent"] as const,
};
