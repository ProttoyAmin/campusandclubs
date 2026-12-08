import type {
  ClubJoinWritable,
} from "@campus/api";
import { BaseClient } from "@/settings/api";
import { config } from "@/settings/app";
import type { MemberDetailResponse } from "../types/member-detail";

export interface RolePermissions {
  "manage:members": boolean;
  "manage:posts": boolean;
  "manage:events": boolean;
  "manage:settings": boolean;
}

export interface RoleDetails {
  id: string;
  name: string;
  permissions: RolePermissions;
  is_default: boolean;
  color: string;
  user_count: number;
}

export interface Member {
  id: string;
  user_id: string;
  username: string;
  email: string;
  avatar: string | null;
  roles: string[];
  role_details: RoleDetails[];
  role_names: string[];
  primary_role: string;
  primary_role_details: RoleDetails;
  joined_method: string;
  joined_at: string; // ISO 8601 date string (e.g., "2026-07-30T03:14:01.756818Z")
  /** When their running timeout ends, or null. */
  timed_out_until?: string | null;
  /** Id of their pending leave request, or null. */
  pending_leave_request?: string | null;
}

export type ClubMembershipResponse = {
  // "200": {
  count: number;
  next: string | null;
  previous: string | null;
  results: {
    club_id: string;
    club_name: string;
    club_slug: string;
    club_avatar: string;
    is_member: boolean;
    is_owner: boolean;
    total_members: number;
    total_events: number;
    total_posts: number;
    members: Member[];
  };
};
// }

export class MembershipClient extends BaseClient<
  ClubMembershipResponse,
  ClubJoinWritable,
  unknown
> {
  constructor() {
    super(config.api.v1.clubs.base);
  }

  public async list(clubId: string) {
    return this.client.get<ClubMembershipResponse>(
      `${this.endpoint}${clubId}/members/`,
    );
  }

  public async memberDetails(clubId: string, memberId: string) {
    return this.client.get<ClubMembershipResponse>(
      `${this.endpoint}${clubId}/members/${memberId}/`,
    );
  }

  /** Member details by username. */
  public async memberDetail(clubId: string, username: string) {
    return this.client.get<MemberDetailResponse>(
      `${this.endpoint}${clubId}/members/${encodeURIComponent(username)}/`,
    );
  }

  public async searchMembers(clubId: string, query: string) {
    return this.client.get<ClubMembershipResponse>(
      `${this.endpoint}${clubId}/members/?q=${query}`,
    );
  }
}

export const membershipClient = new MembershipClient();
