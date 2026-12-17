import type { AxiosInstance } from "axios";
import type {
  ClubJoin,
} from "@campus/api";
import { BaseClient, endpoints } from "@/settings/api";
import type { MemberDetailResponse } from "../types/member-detail";

export interface RolePermissions {
  "manage:members": boolean;
  "manage:posts": boolean;
  "manage:events": boolean;
  "manage:settings": boolean;
}

/** Comparable rank: compare `top` first, then `total`. Higher = more powerful. */
export interface MemberRank {
  top: number;
  total: number;
}

export interface RoleDetails {
  id: string;
  name: string;
  /** The club-wide @everyone role; not shown as an assigned role. */
  is_everyone?: boolean;
  permissions: RolePermissions;
  is_default: boolean;
  color: string;
  user_count: number;
  /** Position among the club's roles (1 = top). */
  rank?: { top: number; total: number };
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
  /** As high as their highest role (@everyone included); the owner ranks above all. */
  rank: MemberRank;
  is_owner: boolean;
  /** Highest-ranked role other than @everyone, or null. */
  top_role: { id: string; name: string; color: string | null; rank: MemberRank } | null;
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
  ClubJoin,
  unknown
> {
  constructor(client?: AxiosInstance) {
    super(endpoints.v1.clubs.base, client);
  }

  public async list(clubId: string) {
    // No paging in the UI yet ("Load more" comes later): take the server's max page.
    return this.client.get<ClubMembershipResponse>(
      `${this.endpoint}${clubId}/members/`,
      { params: { page_size: 100 } },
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
