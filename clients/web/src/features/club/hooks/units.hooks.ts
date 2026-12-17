/** Reads for club units. Every key sits under clubKeys.units(clubId). */
import { useQuery } from "@tanstack/react-query";
import { club } from "../services/clubs";
import { clubKeys } from "../queries/keys";

/** GET /clubs/:id/units/ (any member; 404 while Units is off) */
export const useClubUnits = (clubId?: string, { archived = false, enabled = true } = {}) =>
    useQuery({
        queryKey: clubKeys.unitList(clubId ?? "", archived),
        queryFn: () => club.units.list(clubId!, archived),
        enabled: enabled && Boolean(clubId),
    });

/** GET /clubs/:id/units/:unitId/members/ (any member) */
export const useUnitMembers = (clubId?: string, unitId?: number | null) =>
    useQuery({
        queryKey: clubKeys.unitMembers(clubId ?? "", unitId ?? 0),
        queryFn: () => club.units.members(clubId!, unitId!),
        enabled: Boolean(clubId) && Boolean(unitId),
    });

/** GET /clubs/:id/roles/ (same cache as the roles sidebar) */
export const useClubRoleList = (clubId?: string, slug?: string) =>
    useQuery({
        queryKey: clubKeys.roles(slug ?? ""),
        queryFn: () => club.roles(clubId!),
        enabled: Boolean(clubId) && Boolean(slug),
    });
