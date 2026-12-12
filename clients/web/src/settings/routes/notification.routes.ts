export const notificationRoutes = {
    base: "/notifications",
    unread: "/notifications/unread",
    read: "/notifications/read",
    requests: {
        base: "/notifications/requests",
    },
    /** Category pages. Rooms only for now (see features/notifications/config/categories.ts). */
    clubs: "/notifications/clubs",
    likes: "/notifications/likes",
    comments: "/notifications/comments",
    mentions: "/notifications/mentions",
} as const;
