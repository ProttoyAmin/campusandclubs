import { createContext, useContext, useMemo, type ReactNode } from "react";
import type { ClubPermission } from "./permissions";
import type { ClubConfigSectionKey } from "./sections";
import {
    canAccessConfigPath,
    canAccessSection,
    clubCan,
    clubCanAny,
    clubCanIn,
    hasUnitRole,
    canOpenConfig,
    isClubAdmin,
    type ClubAccessSubject,
} from "./can-access";

export interface ClubAccess {
    /** False until the club has loaded; every check answers false meanwhile. */
    isReady: boolean;
    isAdmin: boolean;
    /** Every member can open the config area; sections are filtered inside. */
    canOpenConfig: boolean;
    can: (permission: ClubPermission) => boolean;
    canAny: (...permissions: ClubPermission[]) => boolean;
    /** `can`, or granted inside this unit by a unit role (lead included). */
    canIn: (permission: ClubPermission, unitId: number | string) => boolean;
    /** Leads a unit or holds a unit role somewhere. */
    hasUnitRole: boolean;
    canAccessSection: (section: ClubConfigSectionKey) => boolean;
    canAccessPath: (pathname: string) => boolean;
}

const ClubAccessContext = createContext<ClubAccess | null>(null);

/**
 * Exposes the current member's permissions for one club. Mounted by the club
 * shell, so every route under /clubs/:slug/ can call `useClubAccess()`.
 */
export function ClubAccessProvider({
    club,
    children,
}: {
    club: ClubAccessSubject | null | undefined;
    children: ReactNode;
}) {
    const value = useMemo<ClubAccess>(() => {
        const subject = club ?? null;
        return {
            isReady: subject !== null,
            isAdmin: isClubAdmin(subject),
            canOpenConfig: canOpenConfig(subject),
            can: (permission) => clubCan(subject, permission),
            canAny: (...list) => clubCanAny(subject, list),
            canIn: (permission, unitId) => clubCanIn(subject, permission, unitId),
            hasUnitRole: hasUnitRole(subject),
            canAccessSection: (section) => canAccessSection(subject, section),
            canAccessPath: (pathname) => canAccessConfigPath(subject, pathname),
        };
        // React Query keeps `club` referentially stable while its data is unchanged.
    }, [club]);

    return <ClubAccessContext.Provider value={value}>{children}</ClubAccessContext.Provider>;
}

export function useClubAccess(): ClubAccess {
    const access = useContext(ClubAccessContext);
    if (!access) {
        throw new Error("useClubAccess() must be used inside <ClubAccessProvider>.");
    }
    return access;
}
