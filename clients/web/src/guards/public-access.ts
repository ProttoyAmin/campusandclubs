import { matchPath } from "react-router-dom";
import { routes } from "@/settings/routes";

/**
 * What logged-out visitors can see, in one place. The backend twin is
 * `core/policies/public_access.py`; keep the two lists in step.
 *
 * Visitors can VIEW (read-only):
 *   - a club page and its tabs            /clubs/:slug/, /clubs/:slug/media/, /clubs/:slug/posts/
 *     (public clubs in full; private clubs show the preview; secret clubs 404)
 *   - a user profile and its tabs         /@/:username/ (+ posts, reels, reposts, media)
 *     (public profiles in full; private profiles show the preview)
 *   - a single post with its comments     /@/:username/posts/:postId/
 *
 * Everything they try to DO goes through `useRequireAuth()` (guards/guard.tsx):
 * join, apply, follow, like, comment, repost, send. Those ask them to log in
 * and bring them back to the same page afterwards.
 *
 * To open another page to visitors: add its pattern below, open the
 * endpoint on the backend (`PublicReadOnly`), and wrap its actions in
 * `requireAuth`. Anything visitors should see *instead of* member data
 * (an "about the app" card, a sign-up prompt) can key off
 * `useRequireAuth().isAuthenticated`.
 */
export const PUBLIC_VIEW_PATTERNS: string[] = [
    routes.club.public.base,
    routes.club.private.media,
    routes.club.private.posts,
    routes.user.public.profile,
    routes.user.private.profile.posts.list,
    routes.user.private.profile.posts.detail,
    routes.user.private.profile.reels,
    routes.user.private.profile.reposts,
    routes.user.private.profile.media,
];

/**
 * Paths that look like a public pattern but are not, e.g. /clubs/create/
 * matches /clubs/:slug/. Checked first.
 */
export const NEVER_PUBLIC_PATTERNS: string[] = [
    routes.club.private.list,
    routes.club.private.create,
];

const matchesAny = (patterns: string[], pathname: string) =>
    patterns.some((pattern) => matchPath(pattern, pathname));

/** Can a logged-out visitor open this path? */
export const isPublicView = (pathname: string) =>
    !matchesAny(NEVER_PUBLIC_PATTERNS, pathname) && matchesAny(PUBLIC_VIEW_PATTERNS, pathname);

/** Why a visitor is asked to log in, shown in the prompt. */
export type AuthRequiredAction =
    | "join"
    | "apply"
    | "follow"
    | "like"
    | "comment"
    | "repost"
    | "send"
    | "default";

export const AUTH_REQUIRED_MESSAGES: Record<AuthRequiredAction, string> = {
    join: "Log in to join this club.",
    apply: "Log in to apply to this club.",
    follow: "Log in to follow people.",
    like: "Log in to like posts.",
    comment: "Log in to join the conversation.",
    repost: "Log in to repost.",
    send: "Log in to send posts to friends.",
    default: "Log in to continue.",
};
