import { clubConfigRoleMenu } from "@/config/menu";
import { useRoleLayoutOutlet } from "@/features/club/context/club-layout-context";
import Permissions from "@/features/club/pages/private/config-club/roles-permissions/permissions";
import RoleMembers from "@/features/club/pages/private/config-club/roles-permissions/role-members";
import { Field, FieldLabel } from "design/components/ui/field";
import { Input } from "design/components/ui/input";
import { NavLink, useLocation, useParams } from "react-router-dom";
import { useClubAccess } from "@/features/club/access";
import { useClubPermissions } from "@/features/club/hooks/club.hooks";
import type { RoleScope } from "@/features/club/types";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "design/components/ui/select";
import { FieldDescription } from "design/components/ui/field";

const SCOPE_ITEMS: { value: RoleScope; label: string; help: string }[] = [
  { value: "club", label: "Club-wide", help: "Holds its permissions everywhere in the club." },
  { value: "unit", label: "Inside a unit", help: "Given inside one unit; its permissions only count there and in the units under it." },
  { value: "any", label: "Club-wide or inside a unit", help: "Can be given either way." },
];

const RoleDetail = () => {
  const { club, editedRole, setEditedRole, isLoading, isDraft, setPermissions } = useRoleLayoutOutlet();
  const { can } = useClubAccess();
  const unitsOn = (club?.modules ?? []).includes("units");
  const { data: catalogue } = useClubPermissions(club?.id ?? "");
  const scope: RoleScope = editedRole?.scope ?? "club";

  // A new scope drops the picked permissions that can't be held there.
  const changeScope = (next: RoleScope) => {
    setEditedRole((role) => (role ? { ...role, scope: next } : role));
    if (next === "any" || !catalogue) return;
    const fits = new Set(
      (catalogue.groups ?? [])
        .flatMap((g) => g.permissions)
        .filter((p) => !p.scopes || p.scopes.includes(next))
        .map((p) => p.codename),
    );
    const allowedIds = new Set(
      (catalogue.details ?? []).filter((d) => fits.has(d.codename)).map((d) => d.id),
    );
    setPermissions((current) => ({ permissions: current.permissions.filter((id) => allowedIds.has(id)) }));
  };
  const { roleId: routeRoleId } = useParams();
  const roleId = routeRoleId ?? "";
  const { pathname } = useLocation();
  const menu = clubConfigRoleMenu(club.slug, roleId);
  const activeTab = menu.find((item) => item.isActive(pathname)) ?? menu[0];

  const tabLink = (item: (typeof menu)[number]) =>
    typeof item.link === "function" ? item.link(roleId) : item.link;

  return (
    <div className="space-y-6">
      {/* Links that replace the history entry: the tabs are one page, so Back
          leaves the role (to the roles list) instead of stepping through tabs. */}
      <nav className="flex w-full justify-start gap-4 border-b">
        {menu.map((item) => (
          <NavLink
            key={item.id}
            to={tabLink(item)}
            replace
            className={() =>
              `-mb-px border-b-2 px-1 py-2 text-sm font-medium transition-colors ${item.id === activeTab.id ? "border-foreground text-foreground" : "border-transparent text-muted-foreground hover:text-foreground"}`
            }
          >
            {item.label}
          </NavLink>
        ))}
      </nav>

      <div>
        {activeTab.id === 1 && (
          isLoading ? (
            <p className="text-sm text-muted-foreground">Loading role…</p>
          ) : (
            <div className="max-w-xl space-y-6">
              <Field>
                <FieldLabel htmlFor="role-name">Role name</FieldLabel>
                <Input
                  id="role-name"
                  value={editedRole?.name ?? ""}
                  onChange={(event) =>
                    setEditedRole((role) =>
                      role ? { ...role, name: event.target.value } : role,
                    )
                  }
                  placeholder="Role name"
                  minLength={2}
                  maxLength={50}
                  required
                  disabled={!editedRole || !can("roles.manage")}
                />
              </Field>
              <Field>
                <FieldLabel htmlFor="role-color">Role color</FieldLabel>
                <div className="flex items-center gap-3">
                  <Input
                    id="role-color"
                    value={editedRole?.color ?? ""}
                    onChange={(event) =>
                      setEditedRole((role) =>
                        role ? { ...role, color: event.target.value } : role,
                      )
                    }
                    placeholder="#4455AA"
                    maxLength={9}
                    disabled={!editedRole || !can("roles.manage")}
                  />
                  <span
                    aria-label="Role color preview"
                    className="size-8 shrink-0 rounded-full border"
                    style={{
                      backgroundColor: editedRole?.color ?? "transparent",
                    }}
                  />
                </div>
              </Field>
              {(unitsOn || scope !== "club") && (
                <Field>
                  <FieldLabel>Where it applies</FieldLabel>
                  {isDraft ? (
                    <Select
                      items={SCOPE_ITEMS}
                      value={scope}
                      onValueChange={(value) => value && changeScope(value as RoleScope)}
                      disabled={!editedRole || !can("roles.manage")}
                    >
                      <SelectTrigger className="w-full">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        {SCOPE_ITEMS.map((item) => (
                          <SelectItem key={item.value} value={item.value}>
                            {item.label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  ) : (
                    <p className="text-sm">{SCOPE_ITEMS.find((i) => i.value === scope)?.label}</p>
                  )}
                  <FieldDescription>
                    {SCOPE_ITEMS.find((i) => i.value === scope)?.help}
                    {!isDraft && " It's set when the role is created."}
                  </FieldDescription>
                </Field>
              )}
            </div>
          )
        )}
        {activeTab.id === 2 && <Permissions />}
        {activeTab.id === 3 && <RoleMembers />}
      </div>
    </div>
  );
};

export default RoleDetail;
