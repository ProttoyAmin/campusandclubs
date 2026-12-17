/** Post query keys. */
export const postKeys = {
    /** Prefix of every post key (lists, media lists, feed, threads). */
    all: () => ["posts"] as const,
    /** usePosts().listWithMedia / listWithoutMedia */
    media: (withMedia: "True" | "False") => ["posts", "media", withMedia] as const,
    /** useFeed (posts feature) */
    feed: () => ["posts", "feed"] as const,
    /** usePost(id).thread: the post with its ancestors and replies (GET /posts/<id>/). */
    detail: (id: string) => ["posts", id] as const,
    /** Post activity tabs: who liked / reposted, and quotes. */
    activity: (id: string, tab: "likes" | "reposts" | "quotes") => ["posts", id, "activity", tab] as const,
};
