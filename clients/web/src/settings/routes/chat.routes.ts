export const chatRoutes = {
    chats: "/chats/",
    requests: "/chats/requests",
    /** a message request opened from the requests list (keeps that list in the sidebar) */
    requestInbox: "/chats/requests/:id",
    archived: "/chats/archived",
    archivedInbox: "/chats/archived/:id",
    inbox: "/chats/:id",
    new: "/chats/new/",
    info: "/chats/:id/info",
    media: "/chats/:id/media",
    members: "/chats/:id/members",
    settings: "/chats/:id/settings",
} as const;

/** Path segments under /chats/ that are pages, not chat ids. */
export const CHAT_RESERVED_SEGMENTS = ["requests", "archived", "new"] as const;
