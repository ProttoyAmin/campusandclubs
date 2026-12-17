import { redirect } from "react-router-dom";
import { routes } from "@/settings/routes";
import ChatEmptyPlaceholder from "@/features/chat/components/chat-empty-placeholder";
import { pageTitle } from "../meta";
import type { RouteNode } from "../types";

/**
 * Children of the ChatsShell branch (noindex is set on the branch).
 *
 * The no-trailing-slash aliases use loader redirects instead of <Navigate>,
 * so SSR answers with a real 302 instead of rendering a page that only
 * redirects after hydration.
 */
/** chat-layout + chat page, mounted under any list path (inbox, requests, archived). */
function conversationRoute(id: string, path: string, title: string): RouteNode {
    return {
        id,
        path,
        page: () => import("@/layouts/chat/chat-layout"),
        meta: { title: pageTitle(title) },
        children: [
            {
                id: `${id}-index`,
                index: true,
                page: () => import("@/features/chat/pages/chat"),
            },
        ],
    };
}

export const chatBranch: RouteNode[] = [
    {
        id: "chat-root-no-slash",
        path: "/@/chats",
        loader: () => redirect(routes.chat.chats),
    },
    {
        id: "chat-root",
        path: routes.chat.chats,
        Component: ChatEmptyPlaceholder,
        meta: { title: pageTitle("Chats") },
    },
    {
        id: "chat-requests",
        path: routes.chat.requests,
        Component: ChatEmptyPlaceholder,
        meta: { title: pageTitle("Message requests") },
    },
    // A request opened from the requests list: same conversation page, but
    // the sidebar keeps showing the requests until the user goes back.
    conversationRoute("request-inbox", routes.chat.requestInbox, "Message request"),
    {
        id: "chat-archived",
        path: routes.chat.archived,
        Component: ChatEmptyPlaceholder,
        meta: { title: pageTitle("Archived chats") },
    },
    conversationRoute("archived-inbox", routes.chat.archivedInbox, "Chat"),
    {
        id: "chat-new-no-slash",
        path: "/@/chats/new",
        loader: () => redirect(routes.chat.new),
    },
    {
        id: "chat-new",
        path: routes.chat.new,
        page: () => import("@/features/chat/pages/new-chat"),
        meta: { title: pageTitle("New message") },
    },
    {
        id: "inbox",
        path: routes.chat.inbox,
        page: () => import("@/layouts/chat/chat-layout"),
        meta: { title: pageTitle("Chat") },
        children: [
            {
                id: "chat-inbox",
                index: true,
                page: () => import("@/features/chat/pages/chat"),
            },
            {
                id: "chat-info",
                path: routes.chat.info,
                page: () => import("@/features/chat/pages/chat-info"),
                meta: { title: pageTitle("Chat info") },
            },
            {
                id: "chat-media",
                path: routes.chat.media,
                page: () => import("@/features/chat/pages/chat-media"),
                meta: { title: pageTitle("Chat media") },
                handle: { parent: routes.chat.info },
            },
            {
                id: "chat-members",
                path: routes.chat.members,
                page: () => import("@/features/chat/pages/chat-members"),
                meta: { title: pageTitle("Chat members") },
                handle: { parent: routes.chat.info },
            },
        ],
    },
];
