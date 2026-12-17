import { routes } from "@/settings/routes";
import { loadForMeta, metaDescription, pageTitle } from "../meta";
import type { MetaDescriptor, NodeLoader, RouteNode } from "../types";
import type { UserProfile } from "@campus/api";

/**
 * Loads the profile for its meta. Same key and fetcher as `useUser(username)`,
 * so the profile page reads it from the cache instead of fetching it again.
 */
const userLoader: NodeLoader = ({ params }, { queryClient, env, api }) =>
    loadForMeta(async () => {
        const { UserClient } = await import("@/features/user/api/user.client");
        // This runtime's client: per request on the server, the tab's in the browser.
        const http = new UserClient(api.v1.user);
        return queryClient.ensureQueryData({
            // Server copy kept apart from the browser one (see clubLoader).
            queryKey: env === "server" ? ["users", params.username, "public"] : ["users", params.username],
            queryFn: async () => {
                const res = await http.getUser(params.username!);
                return res.status === 404 ? null : res.data;
            },
        });
    });

/** Name, bio and avatar from `userLoader`'s data. Private profiles may omit some. */
const userProfileMeta: MetaDescriptor = ({ params, data }) => {
    const user = data as Partial<UserProfile> | null;
    const handle = `@${user?.username ?? params.username ?? "profile"}`;
    const name = user?.name ?? "";
    return {
        title: pageTitle(name ? `${name} (${handle})` : handle),
        description: metaDescription(user?.bio),
        image: user?.avatar || undefined,
    };
};

/** Children of the pathless UserProfileLayout branch. */
export const userBranch: RouteNode[] = [
    {
        id: "user-profile",
        path: routes.user.public.profile,
        page: () => import("@/features/user/pages/public/Profile"),
        // Not a section of its own: show back whenever the user came from another page.
        handle: { parent: "history" },
        loader: userLoader,
        meta: userProfileMeta,
        children: [
            {
                id: "user-profile-posts",
                index: true,
                page: () => import("@/features/user/pages/private/posts/user-posts"),
            },
            {
                id: "user-profile-reels",
                path: routes.user.private.profile.reels,
                page: () => import("@/features/user/pages/private/reels/user-reels"),
            },
            {
                id: "user-profile-reposts",
                path: routes.user.private.profile.reposts,
                page: () =>
                    import("@/features/user/pages/private/reposts/user-reposts"),
            },
            {
                id: "user-profile-media",
                path: routes.user.private.profile.media,
                page: () => import("@/features/user/pages/private/media/user-media"),
            },
        ],
    },
    {
        id: "user-profile-post-activity",
        path: routes.user.private.profile.posts.activity,
        page: () => import("@/features/posts/pages/post-activity"),
        meta: { title: pageTitle("Post activity") },
    },
    {
        id: "user-profile-post",
        path: routes.user.private.profile.posts.detail,
        page: () => import("@/features/user/pages/private/posts/post-detail"),
        meta: ({ params }) => ({
            title: pageTitle(`Post by @${params.username ?? ""}`),
        }),
    },
];

const settingsPage = (
    id: string,
    path: string,
    title: string,
    page: RouteNode["page"],
): RouteNode => ({ id, path, page, meta: { title: pageTitle(title) } });

/** Children of the SettingsLayout branch (noindex is set on the branch). */
export const settingsBranch: RouteNode[] = [
    settingsPage(
        "user-settings",
        routes.settings.base,
        "Settings",
        () =>
            import("@/features/user/pages/private/profile-settings/settings-page"),
    ),
    settingsPage(
        "user-settings-account",
        routes.settings.account.base,
        "Account",
        () => import("@/features/user/pages/private/profile-settings/account-page"),
    ),
    settingsPage(
        "user-settings-affiliations",
        routes.settings.affiliations,
        "Affiliations",
        () =>
            import("@/features/user/pages/private/profile-settings/affiliations-page"),
    ),
    settingsPage(
        "user-settings-privacy",
        routes.settings.privacy.base,
        "Privacy",
        () => import("@/features/user/pages/private/profile-settings/privacy-page"),
    ),
    settingsPage(
        "user-settings-privacy-account",
        routes.settings.privacy.account,
        "Account privacy",
        () =>
            import("@/features/user/pages/private/profile-settings/privacy/account-privacy"),
    ),
    settingsPage(
        "user-settings-sessions",
        routes.settings.account.sessions,
        "Sessions",
        () =>
            import("@/features/user/pages/private/profile-settings/account/sessions-page"),
    ),
    settingsPage(
        "user-settings-privacy-online-status",
        routes.settings.privacy.onlineStatus,
        "Online status",
        () =>
            import("@/features/user/pages/private/profile-settings/privacy/online-status"),
    ),
    settingsPage(
        "user-settings-privacy-messages",
        routes.settings.privacy.messages,
        "Message privacy",
        () =>
            import("@/features/user/pages/private/profile-settings/privacy/message-privacy"),
    ),
    settingsPage(
        "user-settings-privacy-blocked-users",
        routes.settings.privacy.blockedUsers,
        "Blocked users",
        () =>
            import("@/features/user/pages/private/profile-settings/privacy/blocked-users"),
    ),
    settingsPage(
        "user-settings-account-password",
        routes.settings.account.password,
        "Password",
        () =>
            import("@/features/user/pages/private/profile-settings/account/passwords-page"),
    ),
    settingsPage(
        "user-settings-account-preference",
        routes.settings.account.preference,
        "Preferences",
        () =>
            import("@/features/user/pages/private/profile-settings/account/preference"),
    ),
    settingsPage(
        "user-settings-account-connections",
        routes.settings.account.connections,
        "Connected accounts",
        () =>
            import("@/features/user/pages/private/profile-settings/account/connections-page"),
    ),
    settingsPage(
        "user-settings-account-email",
        routes.settings.account.email,
        "Email",
        () =>
            import("@/features/user/pages/private/profile-settings/account/email-page"),
    ),
];
