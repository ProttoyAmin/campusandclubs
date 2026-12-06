/** Post query keys, matching the current useQuery calls in ../hooks exactly. */
export const postKeys = {
    /** usePosts().list; prefix of every post key (media lists, feed, details) */
    all: () => ["posts"] as const,
    /** usePosts().listWithMedia / listWithoutMedia */
    media: (withMedia: "True" | "False") => ["posts", "media", withMedia] as const,
    /** useFeed (posts feature) */
    feed: () => ["posts", "feed"] as const,
    /** usePost(id).retrieve; prefix of its comments */
    detail: (id: string) => ["posts", id] as const,
    /** usePost(id).comments; prefix of each comment's replies */
    comments: (id: string) => ["posts", id, "comments"] as const,
};
