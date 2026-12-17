import { BaseClient, endpoints } from "@/settings/api";
import type {
  ClubCreateRequestWritable,
  PatchedClubUpdateRequest,
  ClubJoin,
  MembershipApplication,
  PaginatedClubList,
  DepartmentTemplate,
} from "@campus/api";
import type { AxiosResponse, AxiosInstance } from "axios";
import type {
  ApplicationCreateRequest,
  ClubCreatePayload,
  ClubDetailExtended,
  ClubPermissionsResponse,
  ClubRoleAssignResponse,
  ClubRoleCreateResponse,
  ClubRoleRetreiveResponse,
  ClubRolesResponse,
  ClubRoleUnassignResponse,
  ClubRoleUpdatePayload,
  ClubSettingsUpdate,
  ClubSettingsUpdated,
  InvitationResponse,
  InviteResponse,
  PaginatedClubPostsResponse,
  PaginatedInvitesResponse,
} from "../types";

/**
 * JSON can't carry files, so a create with an avatar or banner goes out as
 * multipart. Arrays become repeated keys (`department_templates=1&...=2`),
 * which DRF reads as a list. Empty values are left out.
 */
function toCreateBody(data: ClubCreatePayload): ClubCreatePayload | FormData {
  const hasFile = data.avatar instanceof Blob || data.banner instanceof Blob;
  if (!hasFile) {
    const { avatar: _avatar, banner: _banner, ...rest } = data;
    return rest;
  }
  const form = new FormData();
  for (const [key, value] of Object.entries(data)) {
    if (value === null || value === undefined || value === "") continue;
    if (Array.isArray(value)) value.forEach((item) => form.append(key, String(item)));
    else if (value instanceof Blob) form.append(key, value);
    else form.append(key, String(value));
  }
  return form;
}

export class ClubClient extends BaseClient<
  ClubDetailExtended,
  ClubCreateRequestWritable,
  PatchedClubUpdateRequest
> {
  constructor(client?: AxiosInstance) {
    super(endpoints.v1.clubs.base, client);
  }

  async createClub(data: ClubCreatePayload) {
    const response = await this.client.post<ClubDetailExtended>(this.endpoint, toCreateBody(data));
    return response;
  }

  async getClubs(): Promise<AxiosResponse<PaginatedClubList>> {
    const response = await this.client.get<PaginatedClubList>(this.endpoint);
    return response;
  }

  async getDepartmentTemplates(): Promise<AxiosResponse<DepartmentTemplate[]>> {
    const response = await this.client.get<DepartmentTemplate[]>(
      `${this.endpoint}department-templates/`,
    );
    return response;
  }

  async fetchClub(slug: string): Promise<AxiosResponse<ClubDetailExtended>> {
    const response = await this.client.get<ClubDetailExtended>(
      `${this.endpoint}${slug}`,
    );
    return response;
  }

  async fetchClubPosts(
    clubId: string,
    media?: "True" | "False",
  ): Promise<AxiosResponse<PaginatedClubPostsResponse>> {
    const response = await this.client.get<PaginatedClubPostsResponse>(
      `${this.endpoint}${clubId}/posts/`,
      { params: { media: media } },
    );
    return response;
  }

  async updateClub(
    clubId: string,
    data: ClubSettingsUpdate,
  ): Promise<AxiosResponse<ClubSettingsUpdated>> {
    const response = await this.client.patch<ClubSettingsUpdated>(
      `${this.endpoint}${clubId}/`,
      data,
    );
    return response;
  }

  async joinClub(
    clubId: string | number,
  ): Promise<AxiosResponse<ClubJoin>> {
    const response = await this.client.post<ClubJoin>(
      `${this.endpoint}${clubId}/join/`,
    );
    return response;
  }

  async leaveClub(clubId: string | number): Promise<AxiosResponse> {
    const response = await this.client.delete(
      `${this.endpoint}${clubId}/leave/`,
    );
    return response;
  }

  async applyToClub(
    clubId: string | number,
    data: ApplicationCreateRequest,
  ): Promise<AxiosResponse> {
    const response = await this.client.post<MembershipApplication>(
      `${this.endpoint}${clubId}/apply/`,
      data,
    );
    return response;
  }

  async withdrawFromClub(
    clubId: string | number,
    applicationId: string | number,
  ): Promise<AxiosResponse> {
    const response = await this.client.post<MembershipApplication>(
      `${this.endpoint}${clubId}/applications/${applicationId}/withdraw/`,
    );
    return response;
  }

  async getInvites(clubId: string): Promise<AxiosResponse<PaginatedInvitesResponse>> {
    const response = await this.client.get<PaginatedInvitesResponse>(
      `${this.endpoint}${clubId}/invites/`,
    );
    return response;
  }

  async getInvite(code: string): Promise<AxiosResponse<InvitationResponse>> {
    const response = await this.client.get<InvitationResponse>(
      `${this.endpoint}invites/${code}/`,
    );
    return response;
  }

  async createInvite(clubId: string, payload: { invite_type: string, club_id: string }): Promise<AxiosResponse<InviteResponse>> {
    const response = await this.client.post<InviteResponse>(
      `${this.endpoint}${clubId}/invites/`, payload
    );
    return response;
  }

  async acceptInvite(clubId: string, invite_code: string) {
    const response = await this.client.patch<unknown>(
      `${this.endpoint}${clubId}/invites/${invite_code}/accept/`, { code: invite_code }
    );
    return response;
  }

  async removeInvite(clubId: string, invite_code: string) {
    const response = await this.client.delete<unknown>(
      `${this.endpoint}${clubId}/invites/${invite_code}/remove/`
    );
    return response;
  }

  async getClubPermissions(clubId: string): Promise<AxiosResponse<ClubPermissionsResponse>> {
    const response = await this.client.get<ClubPermissionsResponse>
      (
        `${this.endpoint}${clubId}/permissions/`
      );
    return response;
  }

  async getClubRoles(clubId: string): Promise<AxiosResponse<ClubRolesResponse>> {
    const response = await this.client.get<ClubRolesResponse>
      (
        `${this.endpoint}${clubId}/roles/`
      );
    return response;
  }

  async getRoleDetail(clubId: string, roleId: string): Promise<AxiosResponse<ClubRoleRetreiveResponse>> {
    const response = await this.client.get<ClubRoleRetreiveResponse>
      (
        `${this.endpoint}${clubId}/roles/${roleId}/`
      );
    return response;
  }

  async updateRole(
    clubId: string,
    roleId: string,
    data: ClubRoleUpdatePayload,
  ): Promise<AxiosResponse<ClubRoleRetreiveResponse>> {
    return this.client.patch<ClubRoleRetreiveResponse>(
      `${this.endpoint}${clubId}/roles/${roleId}/`,
      data,
    );
  }

  async createClubRole(
    clubId: string,
    data: ClubRoleUpdatePayload,
  ): Promise<AxiosResponse<ClubRoleCreateResponse>> {
    return this.client.post<ClubRoleCreateResponse>(
      `${this.endpoint}${clubId}/roles/`,
      data,
    );
  }

  /** `userIds` are user ids (Member.user_id), not membership ids. */
  async assignRoleMembers(
    clubId: string,
    roleId: string,
    userIds: string[],
  ): Promise<AxiosResponse<ClubRoleAssignResponse>> {
    return this.client.post<ClubRoleAssignResponse>(
      `${this.endpoint}${clubId}/roles/${roleId}/assign/`,
      { member_ids: userIds },
    );
  }

  /** DELETE .../assign/: take the role away. `userIds` are user ids. */
  async unassignRoleMembers(
    clubId: string,
    roleId: string,
    userIds: string[],
  ): Promise<AxiosResponse<ClubRoleUnassignResponse>> {
    return this.client.delete<ClubRoleUnassignResponse>(
      `${this.endpoint}${clubId}/roles/${roleId}/assign/`,
      { data: { member_ids: userIds } },
    );
  }
}

export const clubClient = new ClubClient();
