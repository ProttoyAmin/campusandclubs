/**
 * Units: the groups inside a club (departments, teams, committees...).
 * Shapes of /clubs/:id/units/ (apps/clubs/viewss/unit).
 */
import type { UserMinimal } from "@campus/api";

/** A member as a unit shows them. */
export type UnitMemberBrief = {
    /** Membership id. */
    id: number;
    user_id: string;
    username: string;
    user: UserMinimal;
};

export type Unit = {
    id: number;
    name: string;
    description: string;
    /** "#RRGGBB" or "" */
    color: string;
    parent: number | null;
    /** 1 for a top-level unit. */
    depth: number;
    member_count: number;
    lead: UnitMemberBrief | null;
    /** What you may do here beyond your club-wide permissions. */
    my_permissions: string[];
    is_archived: boolean;
    archived_at: string | null;
    created_at: string;
    updated_at: string;
};

export type UnitList = {
    /** What the club calls its units ("Departments", "Teams"...). */
    unit_label: string;
    max_depth: number;
    /** Parents before children, siblings by name. */
    units: Unit[];
};

export type UnitRoleBrief = {
    id: number;
    name: string;
    color: string;
    scope: "club" | "unit" | "any";
    /** The lead role; shown as the Lead badge, changed with the lead picker. */
    is_unit_lead: boolean;
};

export type UnitMemberRow = {
    membership: UnitMemberBrief;
    joined_at: string;
    /** Unit roles they hold in this unit. */
    roles: UnitRoleBrief[];
    is_lead: boolean;
};

export type UnitWrite = {
    name?: string;
    description?: string;
    color?: string;
    parent?: number | null;
};

export type UnitMembersAdded = { added: string[]; already_in: string[] };
export type UnitRoleAssigned = { assigned: string[]; already_had: string[] };
export type UnitRoleRemoved = { removed: string[]; did_not_have: string[] };
