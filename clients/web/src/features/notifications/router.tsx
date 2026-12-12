import { routes } from "@/settings/routes";
import React from "react";
import RequestsNotificationPage from "./pages/requests";



const NotifcationBase = React.lazy(() => import("./pages"));
const ClubsPage = React.lazy(() => import("./pages/clubs"));
const LikesPage = React.lazy(() => import("./pages/likes"));
const CommentsPage = React.lazy(() => import("./pages/comments"));
const MentionsPage = React.lazy(() => import("./pages/mentions"));


export const notificationRoutes = [
    {
        id: "notifications",
        path: routes.notification.base,
        element: <NotifcationBase />,
    },
    {
        id: "requests",
        path: routes.notification.requests.base,
        element: <RequestsNotificationPage />,
    },
    { id: "notification-clubs", path: routes.notification.clubs, element: <ClubsPage /> },
    { id: "notification-likes", path: routes.notification.likes, element: <LikesPage /> },
    { id: "notification-comments", path: routes.notification.comments, element: <CommentsPage /> },
    { id: "notification-mentions", path: routes.notification.mentions, element: <MentionsPage /> },
]
