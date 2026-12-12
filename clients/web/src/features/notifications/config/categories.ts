/**
 * The tabs in the notifications header. `ready: false` = a room kept for a
 * category that is not built yet: the tab shows, its page says "coming soon".
 * To build one, give it `verbs` and flip `ready` (the list page filters by them).
 */
import { paths } from "@/settings/routes";
import type { NotificationVerb } from "../types";

export type NotificationCategory = {
    key: string;
    label: string;
    path: string;
    /** Verbs shown in this tab. Undefined = everything. */
    verbs?: NotificationVerb[];
    ready: boolean;
};

export const NOTIFICATION_CATEGORIES: NotificationCategory[] = [
    { key: "all", label: "All", path: paths.private.notification.base, ready: true },
    { key: "requests", label: "Requests", path: paths.private.notification.requests.base, verbs: ["follow_request"], ready: true },
    {
        key: "clubs", label: "Clubs", path: paths.private.notification.clubs, ready: false,
        verbs: ["club_join_accept", "club_join_reject", "club_interview_scheduled", "club_invite", "club_post_removed",
            "club_kicked", "club_banned", "club_unbanned", "club_timed_out", "club_timeout_lifted"],
    },
    { key: "likes", label: "Likes", path: paths.private.notification.likes, verbs: ["like", "post_like"], ready: false },
    { key: "comments", label: "Comments", path: paths.private.notification.comments, verbs: ["comment", "reply"], ready: false },
    { key: "mentions", label: "Mentions", path: paths.private.notification.mentions, verbs: ["mention"], ready: false },
];

export const categoryByKey = (key: string) => NOTIFICATION_CATEGORIES.find((c) => c.key === key);
