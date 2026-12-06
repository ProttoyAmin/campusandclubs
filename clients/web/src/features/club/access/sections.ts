import { routes } from "@/settings/routes";
import type { ClubPermission } from "./permissions";

const config = routes.club.private.config;

export type ClubConfigSectionKey =
    | "overview"
    | "info"
    | "roles"
    | "members"
    | "invites"
    | "submissions"
    | "requests"
    | "settings";

export interface ClubConfigSection {
    /** Route pattern; the section also covers every path nested below it. */
    pattern: string;
    /**
     * The member needs at least one of these. An empty list opens the section
     * to every member of the club.
     */
    anyOf: readonly ClubPermission[];
}

/**
 * The one place that says who may open which part of /clubs/:slug/config/.
 * The config layout guard, the config menu and the header's config button
 * all read from here. To protect a new config page, add its section here.
 *
 * `overview` (the config root) must stay last: it is the fallback that
 * matches any config path no other section claims.
 */
export const CLUB_CONFIG_SECTIONS: Record<ClubConfigSectionKey, ClubConfigSection> = {
    info: { pattern: config.info, anyOf: [] },
    roles: { pattern: config.roles, anyOf: ["roles.manage"] },
    members: { pattern: config.members, anyOf: [] },
    invites: { pattern: config.invites.base, anyOf: ["invites.manage"] },
    submissions: { pattern: config.submissions.base, anyOf: ["forms.manage"] },
    requests: { pattern: config.requests.base, anyOf: ["applications.review"] },
    settings: { pattern: config.settings.base, anyOf: ["club.settings"] },
    overview: { pattern: config.base, anyOf: [] },
};
