import type { ClubAccess, ClubModule, ClubPrivacy } from "./club";
/**
 * Types for the club admin flow: moderation (kick / ban / timeout), leave
 * requests, the settings pages and invite creation. They mirror the backend
 * serializers named next to each type.
 */
import type { UserMinimal } from "@campus/api";

export type Paginated<T> = {
    count: number;
    next: string | null;
    previous: string | null;
    results: T[];
};

/* ------------------------------- moderation ------------------------------- */

export type SanctionType = "kick" | "ban" | "timeout";

/** MemberSanctionSerializer */
export type MemberSanction = {
    id: string;
    type: SanctionType;
    user: UserMinimal;
    reason: string;
    issued_by: UserMinimal | null;
    created_at: string;
    /** Timeouts only. */
    expires_at: string | null;
    /** Unban, or a timeout lifted early. */
    revoked_at: string | null;
    revoked_by: UserMinimal | null;
    is_active: boolean;
};

/** MySanctionStatusSerializer: GET /clubs/:id/sanctions/me/ */
export type MySanctionStatus = {
    is_banned: boolean;
    ban_reason: string | null;
    is_timed_out: boolean;
    timeout_until: string | null;
    timeout_reason: string | null;
};

export type SanctionFilters = {
    type?: SanctionType;
    active?: boolean;
    username?: string;
};

export type TimeoutPayload = { duration_minutes: number; reason?: string };

/* ----------------------------- leave requests ----------------------------- */

export type LeaveApplicationStatus = "pending" | "approved" | "rejected" | "withdrawn";

/** LeaveApplicationSerializer */
export type LeaveApplication = {
    id: string;
    club: string;
    applicant: UserMinimal;
    reason: string | null;
    status: LeaveApplicationStatus;
    reviewed_by: UserMinimal | null;
    reviewed_at: string | null;
    withdrawn_at: string | null;
    created_at: string;
    updated_at: string;
    current_roles?: { id: string; name: string; color: string | null }[];
};

/** MembershipPeriodSerializer (member detail `periods`). */
export type MembershipPeriod = {
    id: string;
    joined_at: string;
    joined_method: string;
    left_at: string | null;
    left_reason: "left" | "leave_approved" | "removed" | "kicked" | "banned" | null;
    roles_snapshot: { id: string; name: string; color: string | null; is_primary: boolean; permissions: string[] }[];
    units_snapshot: { id: string; name: string }[];
    leave_application: string | null;
};

/* -------------------------------- settings -------------------------------- */

export type ApplicationDecision = "manual" | "auto_accept";

/** ClubPreferenceSerializer */
export type ClubPreferences = {
    id: number;
    club: string;
    application_decision: ApplicationDecision;
    allow_reapplication: boolean;
    leave_application: boolean;
    requires_interview: boolean;
    notify_on_new_member: boolean;
    notify_on_new_application: boolean;
    notify_on_event_reminder: boolean;
    /** Auto-accept + requires_interview: auto-accepted applicants skip the interview. */
    skips_interview: boolean;
    /** The Units switch (see ClubModules). */
    units_enabled: boolean;
    unit_label: string;
    created_at: string;
    updated_at: string;
};

/** PATCH /clubs/:id/settings/preferences/: the notification settings. */
export type ClubPreferencesUpdate = Partial<
    Pick<
        ClubPreferences,
        | "notify_on_new_member"
        | "notify_on_new_application"
        | "notify_on_event_reminder"
    >
>;

/** GET/PATCH /clubs/:id/settings/joining/: who sees the club, who can join and how. */
export type ClubJoining = {
    privacy: ClubPrivacy;
    scope: "open" | "intra" | "exclusive";
    access: ClubAccess;
    /** These apply while access is "application". */
    application_decision: ApplicationDecision;
    allow_reapplication: boolean;
    requires_interview: boolean;
    /** Members ask to leave and reviewers decide. */
    leave_application: boolean;
    /** Only clubs with an institute can be exclusive or intra. */
    can_limit_scope: boolean;
    /** Applications still to decide; they stay reviewable after switching access. */
    waiting_applications: number;
    /** Auto-accept with interviews on: auto-accepted people skip the interview. */
    skips_interview: boolean;
};

export type ClubJoiningUpdate = Partial<
    Pick<
        ClubJoining,
        | "privacy"
        | "scope"
        | "access"
        | "application_decision"
        | "allow_reapplication"
        | "requires_interview"
        | "leave_application"
    >
>;

export type ClubStatus = "active" | "paused" | "archived" | "suspended";

/** ClubSettingsSerializer: GET /clubs/:id/settings/ */
export type ClubSettings = {
    id: string;
    name: string;
    slug: string;
    about: string | null;
    rules: string | null;
    category: number | null;
    category_name: string | null;
    privacy: "public" | "private" | "secret";
    access: "instant" | "application" | "invite_only";
    scope: "open" | "intra" | "exclusive";
    status: ClubStatus;
    paused_at: string | null;
    origin: string | null;
    allow_public_posts: boolean;
    avatar: string | null;
    banner: string | null;
    preferences: ClubPreferences;
    can_change_status: boolean;
};

export type ClubProfileUpdate = {
    name?: string;
    about?: string;
    rules?: string;
    category?: number | null;
    /** Club posts can be shown outside the club. */
    allow_public_posts?: boolean;
};

/* --------------------------------- invites -------------------------------- */

/** Body of POST /clubs/:id/invites/. Anything beyond the default needs roles.assign. */
export type InviteCreatePayload = {
    invite_type: "club" | "event";
    /** Days until the invite expires. The backend default is 30. */
    expires_in?: number;
    max_uses?: number | null;
    message?: string | null;
    role_id?: string | null;
    event_id?: string | null;
};

export const DEFAULT_INVITE_DAYS = 30;

/** GET/PATCH /clubs/:id/settings/modules/ */
export type ClubModules = {
    /** What the club calls its units, e.g. "Departments" or "Teams". */
    unit_label: string;
    /** Every module and whether it's on. Applications, interviews and leave
     * requests follow the joining settings; only `switchable` ones are toggled here. */
    modules: Record<ClubModule, boolean>;
    switchable: ClubModule[];
};

export type ClubModulesUpdate = {
    /** Only switchable modules (Units). */
    modules?: Partial<Record<ClubModule, boolean>>;
    unit_label?: string;
};
