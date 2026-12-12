import { BaseClient, endpoints } from "@/settings/api";
import type {
  ClubDetail,
  ClubCreateRequestWritable,
  PatchedClubDetailRequest,
  ClubsUpdate2Response,
  MembershipApplicationCreateRequest,
  ClubJoinRequest,
  PaginatedClubList,
  DepartmentTemplate,
  Post,
  Institute,
  UserMinimal,
} from "@campus/api";
import type { AxiosResponse, AxiosInstance } from "axios";
import type { Scope } from "validation/club";

export type PaginaatedClubPostsResponse = {
  count: number;
  next: string | null;
  previous: string | null;
  results: Post[];
};


export type AnswerCreateRequest = {
  question_id: string | number;
  answer: string;
}

export type ApplicationCreateRequest = {
  message: string;
  answers: AnswerCreateRequest[];
}

export type ClubAccess = "instant" | "application" | "invite_only";
export type ClubPrivacy = "public" | "private" | "secret";

export interface ClubDetailExtended extends Omit<ClubDetail, 'origin'> {
  origin: Institute;
  me_permissions: string[];
  /** How people join. Replaces `join_mode` (kept in sync by the backend for now). */
  access: ClubAccess;
  active_since: string | null;
  archived_at: string | null;
  suspended_at: string | null;
}

/** PATCH /clubs/:id/settings/privacy-join-mode/ (request and response). */
export type ClubPrivacyUpdate = { privacy: ClubPrivacy; access: ClubAccess };


export type InviteResponse = {
  id: string
  invite_type: string
  link: string
  club: {
    id: string
    name: string
    origin: any
    avatar: any
    banner: any
    url: string
    slug: string
  }
  created_by: UserMinimal
  /**
   * Club invite lists only: whether you may pause or remove it (invites.manage
   * and its creator ranks below you, or it's yours). Absent elsewhere.
   */
  can_manage?: boolean
}

export type InvitationResponse = {
  detail: string
  action: string
  data: InviteResponse
}

export type PaginaatedInvitesResponse = {
  count: number;
  next: string | null;
  previous: string | null;
  results: InviteResponse[];
};

/** One permission inside a tier group (permission_registry.grouped()). */
export type ClubPermissionsType = {
  codename: string;
  label: string;
  description: string;
  resource: string;
  action: string;
  weight: number;
  implies: Array<string>
}

export type ClubPermissionsResponse = {
  club_id: string;
  club_name: string;
  total_permissions: number;
  permissions: string[];
  details: {
    id: number;
    name: string;
    weight: number;
    codename: string
  }[]
  groups: ClubPermissionGroup[]
}

export type ClubPermissionTier = "content" | "people" | "governance";

/** A tier of permissions, lightest first. */
export type ClubPermissionGroup = {
  tier: ClubPermissionTier;
  label: string;
  permissions: ClubPermissionsType[];
};

/** A permission as it appears on a role (RoleDetailSerializer.get_permissions). */
export type RolePermission = {
  id: number;
  codename: string;
  name: string;
  weight: number;
};

export type Role = {
  id: string
  name: string
  permissions: Array<RolePermission>
  is_default: boolean
  color: string
  user_count: number
  readonly rank?: {
    top: number
    total: number
  }
  memberships: {
    id: number
    member: UserMinimal
  }[]
}

export type ClubRolesResponse = {
  club_id: string
  club_name: string
  total_roles: number
  roles: Array<Role>
}

export type ClubRoleRetreiveResponse = {
  success: boolean
  message: string
  data: Role
}

/** POST /clubs/:id/roles/ -> 201. The role comes back without memberships. */
export type ClubRoleCreateResponse = {
  club_id: string;
  club_name: string;
  role: Omit<Role, "memberships" | "permissions"> & {
    permissions: number[];
    is_everyone: boolean;
    rank: { top: number; total: number };
  };
};

export type ClubRoleAssignResponse = {
  success: boolean;
  message: string;
  data: { assigned: string[]; already_had: string[] };
};

export type ClubRoleUpdatePayload = {
  name: string;
  color: string | null;
  permissions: number[];
};



export class ClubClient extends BaseClient<
  ClubDetailExtended,
  ClubCreateRequestWritable,
  PatchedClubDetailRequest
> {
  constructor(client?: AxiosInstance) {
    super(endpoints.v1.clubs.base, client);
  }

  async createClub(data: ClubCreateRequestWritable) {
    const response = await this.client.post<ClubDetail>(this.endpoint, data);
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
  ): Promise<AxiosResponse<PaginaatedClubPostsResponse>> {
    const response = await this.client.get<PaginaatedClubPostsResponse>(
      `${this.endpoint}${clubId}/posts/`,
      { params: { media: media } },
    );
    return response;
  }

  async updateClub(
    clubId: string,
    data: PatchedClubDetailRequest,
  ): Promise<AxiosResponse<ClubsUpdate2Response>> {
    const response = await this.client.patch<ClubsUpdate2Response>(
      `${this.endpoint}${clubId}/`,
      data,
    );
    return response;
  }

  async updateClubPrivacy(clubId: string, data: ClubPrivacyUpdate) {
    const response = await this.client.patch<ClubPrivacyUpdate>(
      `${this.endpoint}${clubId}/settings/privacy-join-mode/`,
      data,
    );
    return response;
  }

  async updateClubScope(clubId: string, data: { scope: Scope }) {
    const response = await this.client.patch<ClubsUpdate2Response>(
      `${this.endpoint}${clubId}/settings/scope/`,
      data,
    );
    return response;
  }

  async joinClub(
    clubId: string | number,
  ): Promise<AxiosResponse<ClubJoinRequest>> {
    const response = await this.client.post<ClubJoinRequest>(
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
    const response = await this.client.post<MembershipApplicationCreateRequest>(
      `${this.endpoint}${clubId}/apply/`,
      data,
    );
    return response;
  }

  async withdrawFromClub(
    clubId: string | number,
    applicationId: string | number,
  ): Promise<AxiosResponse> {
    const response = await this.client.post<MembershipApplicationCreateRequest>(
      `${this.endpoint}${clubId}/applications/${applicationId}/withdraw/`,
    );
    return response;
  }

  async getInvites(clubId: string): Promise<AxiosResponse<PaginaatedInvitesResponse>> {
    const response = await this.client.get<PaginaatedInvitesResponse>(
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
}

export const clubClient = new ClubClient();
