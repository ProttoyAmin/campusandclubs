import { clubUnitsClient } from "../../http/units.http";
import type { UnitWrite } from "../../types/units";

/** Units of a club: the tree, members, leads and unit roles. */
class ClubUnitsService {
    private client = clubUnitsClient;

    async list(clubId: string, archived = false) {
        return (await this.client.list(clubId, archived)).data.data;
    }
    async create(clubId: string, data: UnitWrite) {
        return (await this.client.createUnit(clubId, data)).data.data;
    }
    async update(clubId: string, unitId: number, data: UnitWrite) {
        return (await this.client.updateUnit(clubId, unitId, data)).data.data;
    }
    async archive(clubId: string, unitId: number) {
        return (await this.client.archive(clubId, unitId)).data.data;
    }
    async members(clubId: string, unitId: number) {
        return (await this.client.members(clubId, unitId)).data.data;
    }
    async addMembers(clubId: string, unitId: number, userIds: string[]) {
        return (await this.client.addMembers(clubId, unitId, userIds)).data.data;
    }
    async removeMember(clubId: string, unitId: number, userId: string) {
        await this.client.removeMember(clubId, unitId, userId);
    }
    async setLead(clubId: string, unitId: number, userId: string | null) {
        return (await this.client.setLead(clubId, unitId, userId)).data.data;
    }
    async assignRole(clubId: string, roleId: number | string, unitId: number, userIds: string[]) {
        return (await this.client.assignRole(clubId, roleId, unitId, userIds)).data.data;
    }
    async unassignRole(clubId: string, roleId: number | string, unitId: number, userIds: string[]) {
        return (await this.client.unassignRole(clubId, roleId, unitId, userIds)).data.data;
    }
}

export const clubUnitsService = new ClubUnitsService();
