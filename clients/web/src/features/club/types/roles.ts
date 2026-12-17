import type { UserMinimal } from "@campus/api";
import type { ClubModule } from "./club";

/** One permission inside a tier group (permission_registry.grouped()). */
export type ClubPermissionsType = {
  codename: string;
  label: string;
  description: string;
  resource: string;
  action: string;
  weight: number;
  implies: Array<string>
  /** Where a role holding it can be granted. */
  scopes?: Array<"club" | "unit">
  /** The module it belongs to; null when always available. */
  module?: ClubModule | null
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

/** Where a role can be given: the whole club, inside a unit, or both. Set once, on create. */
export type RoleScope = "club" | "unit" | "any";

export type Role = {
  id: string
  name: string
  permissions: Array<RolePermission>
  is_default: boolean
  color: string
  user_count: number
  /** Where the role can be given: the whole club, inside a unit, or both. */
  scope?: RoleScope
  /** Holds "Lead a unit": given only with a unit's lead picker. */
  readonly is_unit_lead?: boolean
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

export type ClubRoleUnassignResponse = {
  success: boolean;
  message: string;
  data: { removed: string[]; did_not_have: string[] };
};

export type ClubRoleUpdatePayload = {
  name: string;
  color: string | null;
  permissions: number[];
  /** Create only; ignored on update. Unit roles need the Units module. */
  scope?: RoleScope;
};
