import { routes } from "@/settings/routes";
import type { ClubModule } from "@/features/club/types";
import type { ClubPermission } from "./permissions";

const config = routes.club.private.config;

export type ClubConfigSectionKey =
    | "overview"
    | "info"
    | "roles"
    | "members"
    | "emails"
    | "units"
    | "invites"
    | "submissions"
    | "leaves"
    | "bans"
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
    /** The section only exists while this module is on. */
    module?: ClubModule;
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
    // "Send emails" (implied by "Manage members" and "Administrator"). The
    // server shows admins every email, other senders only their own.
    emails: { pattern: config.emails, anyOf: ["emails.send"] },
    // Every member sees the club's units; the page shows each control only
    // to those who may use it (units.manage, units.assign, or a unit lead).
    units: { pattern: config.units, anyOf: [], module: "units" },
    // Everyone with invites.create opens it; the page shows the list,
    // pause and revoke only to invites.manage.
    invites: { pattern: config.invites.base, anyOf: ["invites.create", "invites.manage"] },
    // More specific than `submissions` / `settings`, so they come first.
    leaves: { pattern: config.submissions.leaves, anyOf: ["leaves.review"] },
    bans: { pattern: config.settings.bans, anyOf: ["members.ban"] },
    submissions: { pattern: config.submissions.base, anyOf: ["forms.manage"] },
    requests: { pattern: config.requests.base, anyOf: ["applications.review"] },
    settings: { pattern: config.settings.base, anyOf: ["club.settings"] },
    overview: { pattern: config.base, anyOf: [] },
};
