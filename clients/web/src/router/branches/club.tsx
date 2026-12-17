import { routes } from "@/settings/routes";
import { extendMeta, loadForMeta, metaDescription, pageTitle } from "../meta";
import type { MetaDescriptor, NodeLoader, RouteNode } from "../types";
import type { ClubDetailExtended } from "@/features/club/types";

const clubTitle =
    (suffix?: string): MetaDescriptor =>
        ({ params }) => ({
            title: pageTitle(suffix ? `${suffix} · ${params.slug ?? "club"}` : params.slug ?? "Club"),
        });

/** A config page's title plus a one-line description. */
const configPage = (title: string, description: string): MetaDescriptor =>
    extendMeta(clubTitle(title), { description });

/**
 * Loads the club for its meta. Same key and fetcher as `useClub(slug)`, so the
 * club shell reads it from the cache instead of fetching it again (and on the
 * server it is dehydrated into the page with the rest of the cache).
 * The service is imported lazily to keep it out of the router chunk.
 */
const clubLoader: NodeLoader = ({ params }, { queryClient, env, api }) =>
    loadForMeta(async () => {
        const { ClubClient } = await import("@/features/club/http/club.http");
        // This runtime's client: per request on the server, the tab's in the browser.
        const http = new ClubClient(api.v1.user);
        return queryClient.query<ClubDetailExtended>({
            // The server forwards the visitor's cookies, but whether the API accepts
            // them depends on the deployment (same site or not). Until that is
            // settled the server keeps its own key, so a member never hydrates a
            // visitor's view.
            queryKey: env === "server" ? ["club", params.slug, "public"] : ["club", params.slug],
            queryFn: async () => (await http.fetchClub(params.slug!)).data,
        });
    });

/** The club's name, about and avatar from `clubLoader`'s data. */
const clubProfileMeta: MetaDescriptor = ({ params, data }) => {
    const club = data as ClubDetailExtended | null;
    return {
        title: pageTitle(club?.name ?? params.slug ?? "Club"),
        description: metaDescription(club?.about),
        image: club?.avatar || undefined,
    };
};

const config = routes.club.private.config;

/** Children of the pathless ClubMainLayout branch. */
export const clubBranch: RouteNode[] = [
    {
        // routes.tsx registers this as an `index` of a pathless layout under "/",
        // which collides with the home index (so /@/clubs/ fell through to the
        // "/@/:username/" profile route). Giving it its real path fixes that.
        id: "clubs-base",
        path: routes.club.private.list,
        page: () => import("@/features/club/pages/private/clubs"),
        meta: { title: pageTitle("Clubs") },
    },
    {
        id: "club-main",
        path: routes.club.public.base,
        page: () => import("@/features/club/pages/public/club-page"),
        loader: clubLoader,
        meta: clubProfileMeta,
        children: [
            {
                id: "club-posts",
                index: true,
                page: () => import("@/features/club/pages/private/c-posts"),
            },
            {
                id: "club-media",
                path: routes.club.private.media,
                page: () => import("@/features/club/pages/private/c-media"),
                meta: clubTitle("Media"),
            },
        ],
    },
    {
        // Member details, looked up by membership id. Members only.
        id: "club-member-detail",
        path: routes.club.private.memberDetail,
        page: () => import("@/features/club/pages/private/members/member-detail"),
        meta: extendMeta(clubTitle("Member"), { robots: "noindex,nofollow" }),
    },
    {
        id: "club-config-layout",
        path: config.base,
        page: () => import("@/layouts/club/config-layout"),
        meta: extendMeta(clubTitle("Settings"), { robots: "noindex,nofollow" }),
        children: [
            {
                id: "club-config",
                path: config.info,
                page: () => import("@/features/club/pages/private/config-club/info-page"),
                meta: clubTitle("Info"),
            },
            {
                id: "club-roles-permissions",
                path: config.roles,
                page: () => import("@/features/club/pages/private/config-club/permissions-page"),
                meta: clubTitle("Roles"),
            },
            {
                // Pathless: the roles sidebar around /config/roles/:roleId/...
                id: "club-roles-layout",
                page: () => import("@/layouts/club/club-config/roles-layout"),
                meta: clubTitle("Roles"),
                children: [
                    {
                        id: "club-role-detail-layout",
                        path: config.roleId,
                        page: () => import("@/layouts/club/club-config/role-layout"),
                        children: [
                            {
                                id: "club-role-detail",
                                index: true,
                                page: () => import("@/features/club/pages/private/config-club/roles-permissions/role-detail"),
                            },
                            {
                                id: "club-role-permissions",
                                path: config.rolePermissions,
                                // Tabs of the role page: back goes to the roles list.
                                handle: { parent: config.roles },
                                page: () => import("@/features/club/pages/private/config-club/roles-permissions/role-detail"),
                            },
                            {
                                id: "club-role-members",
                                path: config.roleMembers,
                                // Tabs of the role page: back goes to the roles list.
                                handle: { parent: config.roles },
                                page: () => import("@/features/club/pages/private/config-club/roles-permissions/role-detail"),
                            },
                        ],
                    },
                ],
            },
            {
                id: "club-invites",
                path: config.invites.base,
                page: () => import("@/features/club/pages/private/config-club/invite"),
                meta: clubTitle("Invites"),
            },
            {
                id: "club-members",
                path: config.members,
                page: () => import("@/features/club/pages/private/config-club/members-page"),
                meta: clubTitle("Members"),
            },
            {
                id: "club-emails",
                path: config.emails,
                page: () => import("@/features/club/pages/private/config-club/emails/emails-page"),
                meta: configPage("Emails", "Emails sent to club members and how each delivery went."),
            },
            {
                id: "club-units",
                path: config.units,
                page: () => import("@/features/club/pages/private/config-club/units/units-page"),
                meta: configPage("Units", "The club's departments or teams, their leads, members and roles."),
            },
            {
                id: "club-submissions",
                path: config.submissions.base,
                page: () => import("@/features/club/pages/private/config-club/submissions/index"),
                meta: clubTitle("Submissions"),
            },
            {
                id: "club-submissions-form",
                path: config.submissions.form,
                page: () => import("@/features/club/pages/private/config-club/submissions/submission-form"),
                meta: clubTitle("Submission form"),
            },
            {
                id: "club-submissions-leaves",
                path: config.submissions.leaves,
                page: () => import("@/features/club/pages/private/config-club/submissions/leave-applications"),
                meta: configPage("Leave applications", "Review members' requests to leave the club."),
            },
            {
                id: "club-requests-layout",
                path: config.requests.base,
                page: () => import("@/layouts/club/club-config/requests-layout"),
                meta: clubTitle("Requests"),
                children: [
                    {
                        id: "club-requests",
                        index: true,
                        page: () => import("@/features/club/pages/private/config-club/requests-page"),
                    },
                    {
                        id: "club-requests-approved",
                        path: config.requests.approved,
                        page: () => import("@/features/club/pages/private/config-club/requests/approved"),
                    },
                    {
                        id: "club-requests-pending",
                        path: config.requests.pendings,
                        page: () => import("@/features/club/pages/private/config-club/requests/pending"),
                    },
                    {
                        id: "club-requests-rejected",
                        path: config.requests.rejected,
                        page: () => import("@/features/club/pages/private/config-club/requests/rejected"),
                    },
                ],
            },
            {
                id: "club-settings",
                path: config.settings.base,
                page: () => import("@/features/club/pages/private/config-club/settings-page"),
                meta: clubTitle("Settings"),
            },
            {
                id: "club-settings-joining",
                path: config.settings.joining,
                page: () => import("@/features/club/pages/private/config-club/c-settings/joining"),
                meta: configPage("Joining", "Who can see the club, who can join, how they join and how they leave."),
            },
            {
                id: "club-settings-preferences",
                path: config.settings.preferences,
                page: () => import("@/features/club/pages/private/config-club/c-settings/preferences"),
                meta: configPage("Notifications", "What the club tells you about."),
            },
            {
                id: "club-settings-modules",
                path: config.settings.modules,
                page: () => import("@/features/club/pages/private/config-club/c-settings/modules"),
                meta: configPage("Modules", "Features you add to the club, such as units."),
            },
            {
                id: "club-settings-profile",
                path: config.settings.profile,
                page: () => import("@/features/club/pages/private/config-club/c-settings/profile"),
                meta: configPage("Profile", "The club's name, about, rules and public posts."),
            },
            {
                id: "club-settings-media",
                path: config.settings.media,
                page: () => import("@/features/club/pages/private/config-club/c-settings/media"),
                meta: configPage("Avatar & banner", "Upload or remove the club's avatar and banner."),
            },
            {
                id: "club-settings-status",
                path: config.settings.status,
                page: () => import("@/features/club/pages/private/config-club/c-settings/status"),
                meta: configPage("Club status", "Pause or reactivate the club."),
            },
            {
                id: "club-settings-bans",
                path: config.settings.bans,
                page: () => import("@/features/club/pages/private/config-club/c-settings/banned-members"),
                meta: configPage("Banned members", "People banned from the club, and unbanning them."),
            },
        ],
    },
];
