import { useOutletContext } from "react-router-dom";
import type { Dispatch, SetStateAction } from "react";
import type { Club } from "@campus/api";
import type { AppError } from "@/settings/app/error";
import type { ClubDetailExtended, Role } from "../http/club.http";
import type { Member } from "../http/membership.http";

/**
 * Route id of a role that is being created. /config/roles/details/new/...
 * reuses the role layout and its Display / Permissions / Members tabs.
 */
export const DRAFT_ROLE_ID = "new";
export const isDraftRoleId = (roleId: string | undefined) => roleId === DRAFT_ROLE_ID;

/** What the roles sidebar shows for the role being created. */
export type DraftRolePreview = { name: string; color: string };

type ClubOutletContext = {
  club: ClubDetailExtended | undefined;
  isLoading: boolean;
  isError: boolean;
  isPending: boolean;
  
  clubError: AppError<unknown>;
};

type ClubsOutletContext = {
  clubs: Club[] | undefined;
};

type ClubRolesOutletContext = {
  club: ClubDetailExtended;
  roles: Role[];
  /** The role layout reports the draft's name/colour here for the sidebar. */
  setDraftPreview: Dispatch<SetStateAction<DraftRolePreview | null>>;
};

export type RolePermissionsPayload = {
  permissions: number[];
};

type RoleLayoutOutletContext = {
  club: ClubDetailExtended | undefined;
  role: Role | undefined;
  editedRole: Role | null;
  setEditedRole: Dispatch<SetStateAction<Role | null>>;
  editPermissions: RolePermissionsPayload;
  setPermissions: Dispatch<SetStateAction<RolePermissionsPayload>>;
  isDirty: boolean;
  isLoading: boolean;
  /** True while creating a new role (route id `DRAFT_ROLE_ID`). */
  isDraft: boolean;
  /** Members to assign to the new role on save (draft only). */
  draftMembers: Member[];
  setDraftMembers: Dispatch<SetStateAction<Member[]>>;
}

export function useClubOutlet() {
  return useOutletContext<ClubOutletContext>();
}

export function useClubsOutlet() {
  return useOutletContext<ClubsOutletContext>();
}

export function useClubRolesOutlet() {
  return useOutletContext<ClubRolesOutletContext>();
}

export function useRoleLayoutOutlet() {
  return useOutletContext<RoleLayoutOutletContext>()
}
