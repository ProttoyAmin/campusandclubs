/**
 * Pure access checks: no React, no hooks. Safe to call from components,
 * route loaders (server or browser) and tests alike.
 */
import { matchPath } from "react-router-dom";
import type { ClubDetailExtended } from "@/features/club/types";
import { CLUB_ADMIN_PERMISSION, PERMISSION_MODULE, type ClubPermission } from "./permissions";
import { CLUB_CONFIG_SECTIONS, type ClubConfigSectionKey } from "./sections";

/** The only fields the checks read, so a loader can pass a partial club. */
export type ClubAccessSubject = Pick<
    ClubDetailExtended,
    "is_owner" | "is_member" | "me_permissions" | "modules" | "me_unit_permissions"
>;

type MaybeClub = ClubAccessSubject | null | undefined;

/** Owner, or holds the admin permission. */
export function isClubAdmin(club: MaybeClub): boolean {
    if (!club) return false;
    return club.is_owner === true || (club.me_permissions ?? []).includes(CLUB_ADMIN_PERMISSION);
}

/** Whether the permission's module is on (always true for permissions without one). */
export function moduleOn(club: MaybeClub, permission: ClubPermission): boolean {
    const module = PERMISSION_MODULE[permission];
    // Older responses without `modules` keep the previous behaviour.
    if (!module || !club?.modules) return true;
    return club.modules.includes(module);
}

/** Has this exact permission (admins have all of them), and its module is on. */
export function clubCan(club: MaybeClub, permission: ClubPermission): boolean {
    if (!club || !moduleOn(club, permission)) return false;
    return isClubAdmin(club) || (club.me_permissions ?? []).includes(permission);
}

/**
 * Can do this inside one unit: club-wide, or through a unit role held there
 * or in a unit above it (the server folds that into `me_unit_permissions`).
 */
export function clubCanIn(club: MaybeClub, permission: ClubPermission, unitId: number | string): boolean {
    if (clubCan(club, permission)) return true;
    if (!club || !moduleOn(club, "units.manage")) return false;
    return (club.me_unit_permissions?.[String(unitId)] ?? []).includes(permission);
}

/** Holds anything extra in at least one unit (a lead or a unit role). */
export function hasUnitRole(club: MaybeClub): boolean {
    return Object.keys(club?.me_unit_permissions ?? {}).length > 0;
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
    const { anyOf, module } = CLUB_CONFIG_SECTIONS[section];
    if (module && !(club?.modules ?? []).includes(module)) return false;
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
