import { routes } from "@/settings/routes";
import { pageTitle } from "../meta";
import type { RouteNode } from "../types";

/** Children of the NotificationLayout branch (noindex is set on the branch). */
export const notificationBranch: RouteNode[] = [
    {
        id: "notifications",
        path: routes.notification.base,
        page: () => import("@/features/notifications/pages"),
        meta: { title: pageTitle("Notifications") },
    },
    {
        id: "notification-requests",
        path: routes.notification.requests.base,
        page: () => import("@/features/notifications/pages/requests"),
        meta: { title: pageTitle("Requests") },
    },
    // Category tabs: rooms kept for later (features/notifications/config/categories.ts).
    {
        id: "notification-clubs",
        path: routes.notification.clubs,
        page: () => import("@/features/notifications/pages/clubs"),
        meta: { title: pageTitle("Club notifications") },
    },
    {
        id: "notification-likes",
        path: routes.notification.likes,
        page: () => import("@/features/notifications/pages/likes"),
        meta: { title: pageTitle("Likes") },
    },
    {
        id: "notification-comments",
        path: routes.notification.comments,
        page: () => import("@/features/notifications/pages/comments"),
        meta: { title: pageTitle("Comments") },
    },
    {
        id: "notification-mentions",
        path: routes.notification.mentions,
        page: () => import("@/features/notifications/pages/mentions"),
        meta: { title: pageTitle("Mentions") },
    },
];
