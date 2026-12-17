/**
 * Unit endpoints (/clubs/:id/units/...). Every answer is the
 * {success, message, data} envelope; the service unwraps `data`.
 * While the club's Units module is off they all answer 404.
 */
import type { AxiosInstance } from "axios";
import { BaseClient, endpoints } from "@/settings/api";
import type {
    Unit,
    UnitList,
    UnitMemberRow,
    UnitMembersAdded,
    UnitRoleAssigned,
    UnitRoleRemoved,
    UnitWrite,
} from "../types/units";

type Envelope<T> = { success: boolean; message: string; data: T };

export class ClubUnitsClient extends BaseClient<unknown, unknown, unknown> {
    constructor(client?: AxiosInstance) {
        super(endpoints.v1.clubs.base, client);
    }

    private units(clubId: string) {
        return `${this.endpoint}${clubId}/units/`;
    }

    private unit(clubId: string, unitId: number | string) {
        return `${this.units(clubId)}${unitId}/`;
    }

    list(clubId: string, archived = false) {
        return this.client.get<Envelope<UnitList>>(this.units(clubId), {
            params: archived ? { archived: 1 } : undefined,
        });
    }

    createUnit(clubId: string, data: UnitWrite) {
        return this.client.post<Envelope<Unit>>(this.units(clubId), data);
    }

    updateUnit(clubId: string, unitId: number, data: UnitWrite) {
        return this.client.patch<Envelope<Unit>>(this.unit(clubId, unitId), data);
    }

    /** Archives the unit and every unit under it. */
    archive(clubId: string, unitId: number) {
        return this.client.delete<Envelope<{ archived: number }>>(this.unit(clubId, unitId));
    }

    members(clubId: string, unitId: number) {
        return this.client.get<Envelope<UnitMemberRow[]>>(`${this.unit(clubId, unitId)}members/`);
    }

    addMembers(clubId: string, unitId: number, userIds: string[]) {
        return this.client.post<Envelope<UnitMembersAdded>>(`${this.unit(clubId, unitId)}members/`, {
            user_ids: userIds,
        });
    }

    removeMember(clubId: string, unitId: number, userId: string) {
        return this.client.delete(`${this.unit(clubId, unitId)}members/${userId}/`);
    }

    /** `userId: null` clears the lead. */
    setLead(clubId: string, unitId: number, userId: string | null) {
        return this.client.put<Envelope<Unit>>(`${this.unit(clubId, unitId)}lead/`, { user_id: userId });
    }

    /** A unit role, given inside one unit (the role assign endpoint with `unit_id`). */
    assignRole(clubId: string, roleId: number | string, unitId: number, userIds: string[]) {
        return this.client.post<Envelope<UnitRoleAssigned>>(`${this.endpoint}${clubId}/roles/${roleId}/assign/`, {
            member_ids: userIds,
            unit_id: unitId,
        });
    }

    unassignRole(clubId: string, roleId: number | string, unitId: number, userIds: string[]) {
        return this.client.delete<Envelope<UnitRoleRemoved>>(`${this.endpoint}${clubId}/roles/${roleId}/assign/`, {
            data: { member_ids: userIds, unit_id: unitId },
        });
    }
}

export const clubUnitsClient = new ClubUnitsClient();
