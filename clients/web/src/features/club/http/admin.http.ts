import type { AxiosInstance } from "axios";
/**
 * Club admin endpoints: moderation (kick / ban / timeout), leave requests,
 * the settings pages and creating invites with details.
 */
import { BaseClient, endpoints } from "@/settings/api";
import type { InviteResponse } from "../types";
import type {
    ClubJoining,
    ClubJoiningUpdate,
    ClubModules,
    ClubModulesUpdate,
    ClubPreferences,
    ClubPreferencesUpdate,
    ClubProfileUpdate,
    ClubSettings,
    InviteCreatePayload,
    LeaveApplication,
    LeaveApplicationStatus,
    MemberSanction,
    MySanctionStatus,
    Paginated,
    SanctionFilters,
    TimeoutPayload,
} from "../types/admin";

export class ClubAdminClient extends BaseClient<unknown, unknown, unknown> {
    constructor(client?: AxiosInstance) {
    super(endpoints.v1.clubs.base, client);
  }

    private member(clubId: string, username: string) {
        return `${this.endpoint}${clubId}/members/${encodeURIComponent(username)}`;
    }

    /* ------------------------------ moderation ------------------------------ */

    kick(clubId: string, username: string, reason?: string) {
        return this.client.post<MemberSanction>(`${this.member(clubId, username)}/kick/`, { reason: reason ?? "" });
    }

    ban(clubId: string, username: string, reason?: string) {
        return this.client.post<MemberSanction>(`${this.member(clubId, username)}/ban/`, { reason: reason ?? "" });
    }

    unban(clubId: string, username: string) {
        return this.client.delete<MemberSanction>(`${this.member(clubId, username)}/ban/`);
    }

    timeout(clubId: string, username: string, data: TimeoutPayload) {
        return this.client.post<MemberSanction>(`${this.member(clubId, username)}/timeout/`, data);
    }

    liftTimeout(clubId: string, username: string) {
        return this.client.delete<MemberSanction>(`${this.member(clubId, username)}/timeout/`);
    }

    sanctions(clubId: string, filters: SanctionFilters = {}, page = 1) {
        return this.client.get<Paginated<MemberSanction>>(`${this.endpoint}${clubId}/sanctions/`, {
            params: { ...filters, page, page_size: 50 },
        });
    }

    mySanctions(clubId: string) {
        return this.client.get<MySanctionStatus>(`${this.endpoint}${clubId}/sanctions/me/`);
    }

    /* ---------------------------- leave requests ---------------------------- */

    leaveApplications(clubId: string, status?: LeaveApplicationStatus) {
        return this.client.get<LeaveApplication[]>(`${this.endpoint}${clubId}/leave-applications/`, {
            params: status ? { status } : undefined,
        });
    }

    approveLeave(clubId: string, leaveId: string) {
        return this.client.post<LeaveApplication>(`${this.endpoint}${clubId}/leave-applications/${leaveId}/approve/`, {});
    }

    rejectLeave(clubId: string, leaveId: string) {
        return this.client.post<LeaveApplication>(`${this.endpoint}${clubId}/leave-applications/${leaveId}/reject/`, {});
    }

    /* ------------------------------- settings ------------------------------- */

    settings(clubId: string) {
        return this.client.get<ClubSettings>(`${this.endpoint}${clubId}/settings/`);
    }

    preferences(clubId: string) {
        return this.client.get<ClubPreferences>(`${this.endpoint}${clubId}/settings/preferences/`);
    }

    updatePreferences(clubId: string, data: ClubPreferencesUpdate) {
        return this.client.patch<ClubPreferences>(`${this.endpoint}${clubId}/settings/preferences/`, data);
    }

    joining(clubId: string) {
        return this.client.get<ClubJoining>(`${this.endpoint}${clubId}/settings/joining/`);
    }

    updateJoining(clubId: string, data: ClubJoiningUpdate) {
        return this.client.patch<ClubJoining>(`${this.endpoint}${clubId}/settings/joining/`, data);
    }

    /** Any member can read the modules; changing them needs club.settings. */
    modules(clubId: string) {
        return this.client.get<ClubModules>(`${this.endpoint}${clubId}/settings/modules/`);
    }

    updateModules(clubId: string, data: ClubModulesUpdate) {
        return this.client.patch<ClubModules>(`${this.endpoint}${clubId}/settings/modules/`, data);
    }

    updateProfile(clubId: string, data: ClubProfileUpdate) {
        return this.client.patch<ClubSettings>(`${this.endpoint}${clubId}/settings/profile/`, data);
    }

    updateStatus(clubId: string, status: "active" | "paused") {
        return this.client.patch<{ status: string; paused_at: string | null }>(
            `${this.endpoint}${clubId}/settings/status/`,
            { status },
        );
    }

    uploadMedia(clubId: string, kind: "avatar" | "banner", file: File) {
        const form = new FormData();
        form.append(kind, file);
        return this.client.post<{ detail: string; url: string | null }>(
            `${this.endpoint}${clubId}/settings/media/`,
            form,
            { headers: { "Content-Type": "multipart/form-data" } },
        );
    }

    clearMedia(clubId: string, kind: "avatar" | "banner") {
        return this.client.delete<{ detail: string }>(`${this.endpoint}${clubId}/settings/media/`, {
            params: { type: kind },
        });
    }

    /* -------------------------------- invites ------------------------------- */

    createInvite(clubId: string, data: InviteCreatePayload) {
        return this.client.post<InviteResponse>(`${this.endpoint}${clubId}/invites/`, data);
    }

    /* --------------------------------- posts -------------------------------- */

    /** Remove a club post. Moderators must send a reason; authors needn't. */
    removePost(clubId: string, postId: string, reason?: string) {
        return this.client.delete(`${this.endpoint}${clubId}/posts/${postId}/`, {
            data: reason ? { reason } : {},
        });
    }
}

export const clubAdminClient = new ClubAdminClient();
