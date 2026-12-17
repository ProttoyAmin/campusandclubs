import {
  isDraftRoleId,
  useClubRolesOutlet,
} from "@/features/club/context/club-layout-context";
import { useRole } from "@/features/club/hooks/club.hooks";
import { useCreateRoleMutation, useUpdateRoleMutation } from "@/features/club/mutations";
import type { Role } from "@/features/club/types";
import type { Member } from "@/features/club/http/membership.http";
import { paths } from "@/settings/routes";
import AppSnackbar from "@/shared/components/app-snackbar";
import { Button } from "design/components/ui/button";
import React from "react";
import {
  Outlet,
  useBlocker,
  useBeforeUnload,
  useLocation,
  useNavigate,
  useParams,
} from "react-router-dom";
import { useShakeDocument } from "@/shared/hooks/use-screen-shake";
import { toast } from "design/components/ui/toast";

const getPermissionIds = (role: Role) =>
  role.permissions.map((permission) => permission.id);

/** First readable message from a DRF error ({detail} or {field: [msg]}). */
const errorMessage = (error: unknown, fallback: string) => {
  const data = (error as { response?: { data?: unknown } })?.response?.data;
  if (data && typeof data === "object") {
    const record = data as Record<string, unknown>;
    if (typeof record.detail === "string") return record.detail;
    for (const value of Object.values(record)) {
      if (typeof value === "string") return value;
      if (Array.isArray(value) && typeof value[0] === "string") return value[0];
    }
  }
  return fallback;
};

const sortedKey = (ids: number[]) => [...ids].sort((a, b) => a - b).join(",");

/** Starting values for a role that is being created. */
const emptyDraftRole = (id: string): Role => ({
  id,
  name: "",
  color: "#99AAB5",
  permissions: [],
  is_default: false,
  user_count: 0,
  memberships: [],
  scope: "club",
});

/**
 * Edits one role, or creates one when the route id is `DRAFT_ROLE_ID`.
 * The Display / Permissions / Members tabs render through the Outlet and edit
 * the state held here, so switching tabs never loses changes.
 */
const RoleLayout = () => {
  const { club, setDraftPreview } = useClubRolesOutlet();
  const { roleId: routeRoleId } = useParams();
  const roleId = routeRoleId ?? "";
  const isDraft = isDraftRoleId(roleId);
  const navigate = useNavigate();
  const { pathname } = useLocation();

  const { data: roleResponse, isLoading: isRoleLoading } = useRole(
    club.id,
    roleId,
    !isDraft,
  );
  const currentRole = isDraft ? undefined : roleResponse?.data?.data;
  // Feature mutations use the app's QueryClient, so the roles sidebar refreshes.
  const updateRole = useUpdateRoleMutation(club.id, roleId, club.slug);
  const createRole = useCreateRoleMutation(club.id, club.slug);
  const isSaving = updateRole.isPending || createRole.isPending;

  const [savedRole, setSavedRole] = React.useState<Role | null>(null);
  const [editedRole, setEditedRole] = React.useState<Role | null>(null);
  const [editPermissions, setEditPermissions] = React.useState({
    permissions: [] as number[],
  });
  const [draftMembers, setDraftMembers] = React.useState<Member[]>([]);
  const [saveError, setSaveError] = React.useState<string | null>(null);
  const initializedRoleId = React.useRef<string | null>(null);
  /** Set right before a navigation we start ourselves (discarding a draft). */
  const allowLeaveRef = React.useRef(false);

  const shake = useShakeDocument();

  // A draft is unsaved by definition, so its snackbar stays up until Save.
  const isDirty =
    isDraft ||
    Boolean(
      savedRole &&
      editedRole &&
      savedRole.id === editedRole.id &&
      (savedRole.name !== editedRole.name ||
        savedRole.color !== editedRole.color ||
        sortedKey(getPermissionIds(savedRole)) !==
        sortedKey(editPermissions.permissions)),
    );

  const roleRoot = paths.private.club.roleDetail(roleId, club.slug);
  const isInsideRole = (pathname: string) =>
    pathname === roleRoot || pathname.startsWith(`${roleRoot}/`);
  const blocker = useBlocker(
    ({ nextLocation }) =>
      !allowLeaveRef.current && isDirty && !isInsideRole(nextLocation.pathname),
  );
  const blockerRef = React.useRef(blocker);
  blockerRef.current = blocker;

  const blockedKey = blocker.state === "blocked" ? blocker.location.key : null;

  // A new role id means the previous discard (if any) is done.
  React.useEffect(() => {
    allowLeaveRef.current = false;
  }, [roleId]);

  // Load the role (or a blank draft) into the editable state once per role.
  React.useEffect(() => {
    if (isDraft) {
      if (initializedRoleId.current === roleId) return;
      initializedRoleId.current = roleId;
      const draft = emptyDraftRole(roleId);
      setSavedRole(null);
      setEditedRole(draft);
      setEditPermissions({ permissions: [] });
      setDraftMembers([]);
      setSaveError(null);
      return;
    }

    if (!currentRole || initializedRoleId.current === currentRole.id) return;
    initializedRoleId.current = currentRole.id;
    setSavedRole(currentRole);
    setEditedRole(currentRole);
    setEditPermissions({ permissions: getPermissionIds(currentRole) });
    setSaveError(null);
  }, [isDraft, roleId, currentRole]);

  // Keep the temporary sidebar entry in sync with the draft's name and colour.
  React.useEffect(() => {
    if (!isDraft) return;
    setDraftPreview(
      editedRole ? { name: editedRole.name, color: editedRole.color } : null,
    );
  }, [isDraft, editedRole?.name, editedRole?.color, setDraftPreview]);

  // Clear the preview when the draft layout goes away.
  React.useEffect(() => () => setDraftPreview(null), [setDraftPreview]);

  React.useEffect(() => {
    if (blockedKey) shake();
  }, [blockedKey, shake]);

  useBeforeUnload(
    React.useCallback(
      (event: BeforeUnloadEvent) => {
        if (!isDirty) return;
        event.preventDefault();
        event.returnValue = "";
      },
      [isDirty],
    ),
  );

  const handleDiscard = () => {
    setSaveError(null);

    if (isDraft) {
      allowLeaveRef.current = true;
      if (blocker.state === "blocked") blocker.proceed();
      else navigate(paths.private.club.roles(club.slug));
      return;
    }

    if (!savedRole) return;
    setEditedRole(savedRole);
    setEditPermissions({ permissions: getPermissionIds(savedRole) });
    if (blocker.state === "blocked") blocker.proceed();
  };

  const handleCreate = async () => {
    if (createRole.isPending) return;
    const name = editedRole?.name.trim() ?? "";
    if (name.length < 2) {
      setSaveError("Give the role a name (at least 2 characters) on the Display tab.");
      return;
    }

    setSaveError(null);
    try {
      const { role, assignError } = await createRole.mutateAsync({
        payload: {
          name,
          color: editedRole?.color || null,
          permissions: editPermissions.permissions,
          scope: editedRole?.scope ?? "club",
        },
        // The assign endpoint takes user ids, not membership ids. A unit-only
        // role is given inside a unit (Units page), never club-wide.
        userIds: editedRole?.scope === "unit" ? [] : draftMembers.map((member) => member.user_id),
      });

      if (assignError) {
        toast.add({
          title: "Role created, but members weren't added",
          description: errorMessage(assignError, "Add them from the Members tab."),
          type: "error",
        });
      } else {
        toast.add({ title: `Created ${role.name}`, type: "success" });
      }

      // Same tab, real id: /details/new/permissions -> /details/<id>/permissions
      const createdRoot = paths.private.club.roleDetail(role.id, club.slug);
      allowLeaveRef.current = true;
      navigate(pathname.replace(roleRoot, createdRoot), { replace: true });
    } catch (error) {
      setSaveError(errorMessage(error, "The role could not be created. Please try again."));
    }
  };

  const handleSave = async (event: React.SubmitEvent<HTMLFormElement>) => {
    event.preventDefault();

    if (isDraft) {
      await handleCreate();
      return;
    }

    if (!editedRole || !isDirty || updateRole.isPending) return;

    setSaveError(null);
    try {
      const updatedRole = await updateRole.mutateAsync({
        name: editedRole.name.trim(),
        color: editedRole.color,
        permissions: editPermissions.permissions,
      });
      setSavedRole(updatedRole);
      setEditedRole(updatedRole);
      setEditPermissions({ permissions: getPermissionIds(updatedRole) });

      const currentBlocker = blockerRef.current;
      if (currentBlocker.state === "blocked") currentBlocker.proceed();
    } catch (error) {
      const responseError = error as {
        response?: { data?: { detail?: string } };
      };
      setSaveError(
        responseError.response?.data?.detail ??
        "The role could not be saved. Please try again.",
      );
    }
  };

  const isBlocked = blocker.state === "blocked";
  const title = isDraft
    ? isBlocked
      ? "You’re leaving a role that hasn’t been created yet."
      : "New role, not created yet."
    : isBlocked
      ? "You’re leaving this role with unsaved changes."
      : "You have unsaved changes to this role.";
  const hint = isDraft
    ? "Set its name, permissions and members in the tabs, then create it."
    : "Save your changes or discard them before leaving.";

  return (
    <section className="w-full min-w-0">
      <form className="min-w-0 space-y-6 pb-24" onSubmit={handleSave} noValidate={isDraft}>
        <Outlet
          context={{
            club,
            role: currentRole,
            editedRole,
            setEditedRole,
            editPermissions,
            setPermissions: setEditPermissions,
            isDirty,
            isLoading: !isDraft && isRoleLoading,
            isDraft,
            draftMembers,
            setDraftMembers,
          }}
        />

        <AppSnackbar open={isDirty}>
          <div className="min-w-0">
            <p className="text-sm font-semibold">{title}</p>
            <p className="text-sm text-muted-foreground">{saveError ?? hint}</p>
          </div>
          <div className="flex shrink-0 items-center justify-end gap-2">
            <Button
              type="button"
              variant="ghost"
              disabled={isSaving}
              onClick={handleDiscard}
            >
              Discard
            </Button>
            <Button type="submit" disabled={isSaving}>
              {isDraft
                ? createRole.isPending ? "Creating…" : "Create role"
                : updateRole.isPending ? "Saving…" : "Save changes"}
            </Button>
          </div>
        </AppSnackbar>
      </form>
    </section>
  );
};

export default RoleLayout;
