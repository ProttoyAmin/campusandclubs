/**
 * Club types: one source of truth.
 *
 * The generated client (@campus/api) types every SerializerMethodField as
 * `string`. The "Extended" types below replace those fields with what the
 * backend really sends (ClubDetailSerializer), so callers stay fully typed
 * without casts or @ts-ignore. Everything else comes straight from the
 * generated types, so a backend change still shows up here.
 */
import type {
  AccessEnum,
  ClubCreateRequestWritable,
  ClubDetail,
  ClubUpdate,
  Institute,
  MediaList,
  MembershipApplication,
  PrivacyEnum,
  ScopeEnum,
  Post,
  UserMinimal,
} from "@campus/api";

/** How people join: instant, by application or by invite. */
export type ClubAccess = AccessEnum;
export type ClubPrivacy = PrivacyEnum;
export type ClubScope = ScopeEnum;

/** Optional club features (apps/clubs/modules.py). */
export type ClubModule = "applications" | "interviews" | "leave_requests" | "units";
/** The starting setup picked at creation. Not stored. */
export type ClubPreset = "simple" | "university" | "organization";

/** `origin`: the institute the club belongs to, or null for a local club. */
export type ClubOrigin = Pick<Institute, "id" | "name" | "code">;

/** `owner_details` (ClubDetailSerializer.get_owner_details). */
export type ClubOwnerDetails = UserMinimal;

/**
 * `application`: the viewer's latest application here. `{status: null}` when
 * they never applied; null when signed out.
 */
export type ClubApplicationState = MembershipApplication | { status: null };

export interface ClubDetailExtended
  extends Omit<
    ClubDetail,
    | "origin"
    | "owner_details"
    | "avatar"
    | "banner"
    | "media"
    | "application"
    | "join_mode"
    | "access"
    | "privacy"
    | "scope"
    | "slug"
  > {
  /** Always set by the backend (the generated type marks it optional). */
  slug: string;
  readonly origin: ClubOrigin | null;
  readonly owner_details: ClubOwnerDetails;
  readonly avatar: string | null;
  readonly banner: string | null;
  readonly media: MediaList[];
  readonly application: ClubApplicationState | null;
  has_applied: boolean;
  has_withdrawn: boolean;
  is_rejected: boolean;
  access: ClubAccess;
  privacy: ClubPrivacy;
  scope: ClubScope;
  /** Modules that are on. Permissions of the others grant nothing. */
  readonly modules?: ClubModule[];
  /** Unit id -> what you may do inside that unit (and the units under it)
   * beyond `me_permissions`. Empty while Units is off. */
  readonly me_unit_permissions?: Record<string, string[]>;
}

/** True when the viewer has an application waiting for a decision. */
export function hasPendingApplication(
  club: Pick<ClubDetailExtended, "application"> | undefined,
): club is Pick<ClubDetailExtended, "application"> & { application: MembershipApplication } {
  return club?.application?.status === "pending";
}

/** POST /clubs/: the generated type plus `preset`. */
export type ClubCreatePayload = Omit<ClubCreateRequestWritable, "join_mode"> & {
  access: ClubAccess;
  preset?: ClubPreset;
};

/** PATCH /clubs/:id/ (the club's general settings). */
export type ClubSettingsUpdate = {
  privacy?: ClubPrivacy;
  access?: ClubAccess;
  scope?: ClubScope;
  status?: "active" | "paused";
};

/** What PATCH /clubs/:id/ answers with. */
export type ClubSettingsUpdated = ClubUpdate;

export type PaginatedClubPostsResponse = {
  count: number;
  next: string | null;
  previous: string | null;
  results: Post[];
};
