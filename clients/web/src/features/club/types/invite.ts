import type { UserMinimal } from "@campus/api";

export type InviteResponse = {
  id: string;
  invite_type: string;
  link: string;
  club: {
    id: string;
    name: string;
    origin: unknown;
    avatar: string | null;
    banner: string | null;
    url: string;
    slug: string;
  };
  created_by: UserMinimal;
  /**
   * Club invite lists only: whether you may pause or remove it (invites.manage
   * and its creator ranks below you, or it's yours). Absent elsewhere.
   */
  can_manage?: boolean;
};

export type InvitationResponse = {
  detail: string;
  action: string;
  data: InviteResponse;
};

export type PaginatedInvitesResponse = {
  count: number;
  next: string | null;
  previous: string | null;
  results: InviteResponse[];
};
