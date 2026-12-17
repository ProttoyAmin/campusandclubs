/**
 * Club permission codenames, mirrored from the backend registry
 * (`apps/clubs/permission_registry.py` -> `PermissionCodename`).
 *
 * The backend sends these in `club.me_permissions`. It already folds in the
 * @everyone role, expands implied permissions (e.g. `invites.manage` also
 * sends `invites.create`) and gives the owner every codename, so the
 * frontend only ever needs to ask "is this codename in the list?".
 */
import type { ClubModule } from "@/features/club/types";

export const CLUB_PERMISSIONS = [
    // content
    "posts.create",
    "events.create",
    "posts.manage",
    "events.manage",
    "forms.manage",
    // people
    "invites.create",
    "invites.manage",
    "applications.review",
    "leaves.review",
    "emails.send",
    "members.kick",
    "members.ban",
    "members.manage",
    // governance
    "roles.assign",
    "units.assign",
    "roles.manage",
    "unit.lead",
    "club.settings",
    "units.manage",
    "club.admin",
] as const;

export type ClubPermission = (typeof CLUB_PERMISSIONS)[number];

/**
 * Permissions that belong to a module (registry `module=`). While that module
 * is off they grant nothing, even to the owner and administrators.
 */
export const PERMISSION_MODULE: Partial<Record<ClubPermission, ClubModule>> = {
    "forms.manage": "applications",
    "applications.review": "applications",
    "leaves.review": "leave_requests",
    "units.assign": "units",
    "units.manage": "units",
    "unit.lead": "units",
};

/** Holding this permission (or owning the club) passes every check. */
export const CLUB_ADMIN_PERMISSION: ClubPermission = "club.admin";
