import { clubAdminClient } from "../../http/admin.http";
import type {
    ClubJoiningUpdate,
    ClubModulesUpdate,
    ClubPreferencesUpdate,
    ClubProfileUpdate,
    InviteCreatePayload,
    LeaveApplicationStatus,
    SanctionFilters,
    TimeoutPayload,
} from "../../types/admin";

/** Club admin use cases: moderation, leave requests, settings, invites. */
export class ClubAdminService {
    private client = clubAdminClient;

    // moderation
    async kick(clubId: string, username: string, reason?: string) {
        return (await this.client.kick(clubId, username, reason)).data;
    }
    async ban(clubId: string, username: string, reason?: string) {
        return (await this.client.ban(clubId, username, reason)).data;
    }
    async unban(clubId: string, username: string) {
        return (await this.client.unban(clubId, username)).data;
    }
    async timeout(clubId: string, username: string, data: TimeoutPayload) {
        return (await this.client.timeout(clubId, username, data)).data;
    }
    async liftTimeout(clubId: string, username: string) {
        return (await this.client.liftTimeout(clubId, username)).data;
    }
    async sanctions(clubId: string, filters?: SanctionFilters, page?: number) {
        return (await this.client.sanctions(clubId, filters, page)).data;
    }
    async mySanctions(clubId: string) {
        return (await this.client.mySanctions(clubId)).data;
    }

    // leave requests
    async leaveApplications(clubId: string, status?: LeaveApplicationStatus) {
        return (await this.client.leaveApplications(clubId, status)).data;
    }
    async approveLeave(clubId: string, leaveId: string) {
        return (await this.client.approveLeave(clubId, leaveId)).data;
    }
    async rejectLeave(clubId: string, leaveId: string) {
        return (await this.client.rejectLeave(clubId, leaveId)).data;
    }

    // settings
    async settings(clubId: string) {
        return (await this.client.settings(clubId)).data;
    }
    async preferences(clubId: string) {
        return (await this.client.preferences(clubId)).data;
    }
    async updatePreferences(clubId: string, data: ClubPreferencesUpdate) {
        return (await this.client.updatePreferences(clubId, data)).data;
    }
    async joining(clubId: string) {
        return (await this.client.joining(clubId)).data;
    }
    async updateJoining(clubId: string, data: ClubJoiningUpdate) {
        return (await this.client.updateJoining(clubId, data)).data;
    }
    async modules(clubId: string) {
        return (await this.client.modules(clubId)).data;
    }
    async updateModules(clubId: string, data: ClubModulesUpdate) {
        return (await this.client.updateModules(clubId, data)).data;
    }
    async updateProfile(clubId: string, data: ClubProfileUpdate) {
        return (await this.client.updateProfile(clubId, data)).data;
    }
    async updateStatus(clubId: string, status: "active" | "paused") {
        return (await this.client.updateStatus(clubId, status)).data;
    }
    async uploadMedia(clubId: string, kind: "avatar" | "banner", file: File) {
        return (await this.client.uploadMedia(clubId, kind, file)).data;
    }
    async clearMedia(clubId: string, kind: "avatar" | "banner") {
        return (await this.client.clearMedia(clubId, kind)).data;
    }

    // invites
    async createInvite(clubId: string, data: InviteCreatePayload) {
        return (await this.client.createInvite(clubId, data)).data;
    }

    // posts
    async removePost(clubId: string, postId: string, reason?: string) {
        return (await this.client.removePost(clubId, postId, reason)).data;
    }
}

export const clubAdminService = new ClubAdminService();
