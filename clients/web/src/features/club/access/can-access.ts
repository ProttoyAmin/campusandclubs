/**
 * Pure access checks: no React, no hooks. Safe to call from components,
 * route loaders (server or browser) and tests alike.
 */
import { matchPath } from "react-router-dom";
import type { ClubDetailExtended } from "../http/club.http";
import { CLUB_ADMIN_PERMISSION, type ClubPermission } from "./permissions";
import { CLUB_CONFIG_SECTIONS, type ClubConfigSectionKey } from "./sections";

/** The only fields the checks read, so a loader can pass a partial club. */
export type ClubAccessSubject = Pick<ClubDetailExtended, "is_owner" | "is_member" | "me_permissions">;

type MaybeClub = ClubAccessSubject | null | undefined;

/** Owner, or holds the admin permission. */
export function isClubAdmin(club: MaybeClub): boolean {
    if (!club) return false;
    return club.is_owner === true || (club.me_permissions ?? []).includes(CLUB_ADMIN_PERMISSION);
}

/** Has this exact permission (admins have all of them). */
export function clubCan(club: MaybeClub, permission: ClubPermission): boolean {
    if (!club) return false;
    return isClubAdmin(club) || (club.me_permissions ?? []).includes(permission);
}

/** Has at least one of these permissions. */
export function clubCanAny(club: MaybeClub, permissions: readonly ClubPermission[]): boolean {
    return permissions.some((permission) => clubCan(club, permission));
}

/**
 * Can open the config area at all: every member (and the owner). What they
 * see inside is decided per section, so the menu only lists what they can open.
 */
export function canOpenConfig(club: MaybeClub): boolean {
    if (!club) return false;
    return isClubAdmin(club) || club.is_member === true;
}

export function canAccessSection(club: MaybeClub, section: ClubConfigSectionKey): boolean {
    if (!canOpenConfig(club)) return false;
    const { anyOf } = CLUB_CONFIG_SECTIONS[section];
    return anyOf.length === 0 || clubCanAny(club, anyOf);
}

/** Which config section a pathname belongs to, or null outside the config area. */
export function configSectionFor(pathname: string): ClubConfigSectionKey | null {
    for (const key of Object.keys(CLUB_CONFIG_SECTIONS) as ClubConfigSectionKey[]) {
        if (matchPath({ path: CLUB_CONFIG_SECTIONS[key].pattern, end: false }, pathname)) {
            return key;
        }
    }
    return null;
}

/** Access check for a concrete URL. Paths outside the config area are allowed. */
export function canAccessConfigPath(club: MaybeClub, pathname: string): boolean {
    const section = configSectionFor(pathname);
    return section === null || canAccessSection(club, section);
}
