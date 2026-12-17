/** Reads for the club admin flow (moderation, leave requests, settings). */
import { useQuery } from "@tanstack/react-query";
import type { AppError } from "@/settings/app/error";
import { club } from "../services/clubs";
import { clubKeys } from "../queries/keys";
import type { LeaveApplicationStatus, SanctionFilters } from "../types/admin";

/** GET /clubs/:id/settings/ (club.settings) */
export const useClubSettings = (clubId?: string, enabled = true) =>
    useQuery({
        queryKey: clubKeys.settings(clubId ?? ""),
        queryFn: () => club.admin.settings(clubId!),
        enabled: enabled && Boolean(clubId),
    });

/** GET /clubs/:id/settings/preferences/ (club.settings) */
export const useClubPreferences = (clubId?: string, enabled = true) =>
    useQuery({
        queryKey: clubKeys.preferences(clubId ?? ""),
        queryFn: () => club.admin.preferences(clubId!),
        enabled: enabled && Boolean(clubId),
    });

/** GET /clubs/:id/settings/joining/ (club.settings) */
export const useClubJoining = (clubId?: string, enabled = true) =>
    useQuery({
        queryKey: clubKeys.joining(clubId ?? ""),
        queryFn: () => club.admin.joining(clubId!),
        enabled: enabled && Boolean(clubId),
    });

/** GET /clubs/:id/settings/modules/ (any member) */
export const useClubModules = (clubId?: string, enabled = true) =>
    useQuery({
        queryKey: clubKeys.modules(clubId ?? ""),
        queryFn: () => club.admin.modules(clubId!),
        enabled: enabled && Boolean(clubId),
    });

/** GET /clubs/:id/sanctions/ (members.kick) */
export const useSanctions = (clubId?: string, filters: SanctionFilters = {}, enabled = true) =>
    useQuery({
        queryKey: [...clubKeys.sanctions(clubId ?? ""), filters],
        queryFn: () => club.admin.sanctions(clubId!, filters),
        enabled: enabled && Boolean(clubId),
    });

/** GET /clubs/:id/sanctions/me/: am I banned or timed out here? */
export const useMySanctions = (clubId?: string, enabled = true) =>
    useQuery<Awaited<ReturnType<typeof club.admin.mySanctions>>, AppError>({
        queryKey: clubKeys.mySanctions(clubId ?? ""),
        queryFn: () => club.admin.mySanctions(clubId!),
        enabled: enabled && Boolean(clubId),
        retry: false,
    });

/** GET /clubs/:id/leave-applications/?status= (leaves.review) */
export const useLeaveApplications = (clubId?: string, status?: LeaveApplicationStatus, enabled = true) =>
    useQuery({
        queryKey: [...clubKeys.leaveApplications(clubId ?? ""), status ?? "all"],
        queryFn: () => club.admin.leaveApplications(clubId!, status),
        enabled: enabled && Boolean(clubId),
    });
