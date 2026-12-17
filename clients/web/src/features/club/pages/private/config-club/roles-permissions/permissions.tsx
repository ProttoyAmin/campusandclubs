import { useMemo } from "react";
import { useRoleLayoutOutlet } from "@/features/club/context/club-layout-context";
import { useClubPermissions } from "@/features/club/hooks/club.hooks";
import { useClubAccess, type ClubPermission } from "@/features/club/access";
import type { ClubPermissionGroup, ClubPermissionTier } from "@/features/club/types";
import { Checkbox } from "design/components/ui/checkbox";
import { Spinner } from "design/components/ui/spinner";
import { cn } from "design/lib/utils";

/** Sections top to bottom: least to most powerful. */
const TIER_ORDER: ClubPermissionTier[] = ["content", "people", "governance"];

const TIER_DESCRIPTIONS: Record<ClubPermissionTier, string> = {
    content: "Posts, events and application forms.",
    people: "Invites, applications and members.",
    governance: "Roles, club settings and full administrator access.",
};

const Permissions = () => {
    const { club, role, editedRole, editPermissions, setPermissions } = useRoleLayoutOutlet();
    const { can } = useClubAccess();
    const { data, isLoading, isError } = useClubPermissions(club.id);
    const canEditRoles = can("roles.manage");

    // Groups carry codenames; the role is saved with permission ids.
    const idByCodename = useMemo(
        () => new Map((data?.details ?? []).map((p) => [p.codename, p.id])),
        [data?.details],
    );

    // Only permissions that can be granted where this role applies: a
    // club-wide role can't hold unit-only ones (unit.lead), a unit role can't
    // hold club-only ones (kick, ban, settings). A new role uses the scope
    // picked on its Display tab.
    const scope = editedRole?.scope ?? role?.scope ?? "club";
    const groups = useMemo<ClubPermissionGroup[]>(
        () =>
            [...(data?.groups ?? [])]
                .sort((a, b) => TIER_ORDER.indexOf(a.tier) - TIER_ORDER.indexOf(b.tier))
                .map((group) => ({
                    ...group,
                    permissions: group.permissions.filter(
                        (p) => scope === "any" || !p.scopes || p.scopes.includes(scope),
                    ),
                }))
                .filter((group) => group.permissions.length > 0),
        [data?.groups, scope],
    );

    const selectedIds = useMemo(() => new Set(editPermissions.permissions), [editPermissions.permissions]);

    // A checked permission also grants what it implies (e.g. roles.manage -> roles.assign).
    // Show those as included rather than as separately selectable.
    const impliedBy = useMemo(() => {
        const result = new Map<string, string>();
        for (const group of groups) {
            for (const permission of group.permissions) {
                const id = idByCodename.get(permission.codename);
                if (id === undefined || !selectedIds.has(id)) continue;
                for (const implied of permission.implies) {
                    if (!result.has(implied)) result.set(implied, permission.label);
                }
            }
        }
        return result;
    }, [groups, idByCodename, selectedIds]);

    const toggle = (id: number, checked: boolean) => {
        const next = checked
            ? Array.from(new Set([...editPermissions.permissions, id]))
            : editPermissions.permissions.filter((existing) => existing !== id);
        setPermissions({ permissions: next });
    };

    if (isLoading) {
        return (
            <div className="flex justify-center py-8">
                <Spinner />
            </div>
        );
    }

    if (isError || !data) {
        return <p className="text-sm text-muted-foreground">Permissions could not be loaded.</p>;
    }

    return (
        <div className="w-full space-y-8">
            {groups.map((group) => {
                const groupIds = group.permissions
                    .map((p) => idByCodename.get(p.codename))
                    .filter((id): id is number => id !== undefined);
                const selectedInGroup = groupIds.filter((id) => selectedIds.has(id)).length;

                return (
                    <section key={group.tier} className="space-y-3" aria-labelledby={`tier-${group.tier}`}>
                        <header className="flex items-end justify-between gap-4">
                            <div>
                                <h3 id={`tier-${group.tier}`} className="text-sm font-semibold">
                                    {group.label}
                                </h3>
                                <p className="text-xs text-muted-foreground">{TIER_DESCRIPTIONS[group.tier]}</p>
                            </div>
                            <span className="text-xs text-muted-foreground">
                                {selectedInGroup}/{groupIds.length}
                            </span>
                        </header>

                        <ul className="divide-y divide-border rounded-xl border">
                            {group.permissions.map((permission) => {
                                const id = idByCodename.get(permission.codename);
                                if (id === undefined) return null;

                                const explicit = selectedIds.has(id);
                                const includedBy = explicit ? undefined : impliedBy.get(permission.codename);
                                // The backend only lets you grant (or remove) permissions you hold yourself.
                                const youHaveIt = can(permission.codename as ClubPermission);
                                const disabled = !canEditRoles || !youHaveIt || Boolean(includedBy);
                                const inputId = `permission-${permission.codename}`;

                                return (
                                    <li key={permission.codename}>
                                        <label
                                            htmlFor={inputId}
                                            className={cn(
                                                "flex items-start gap-3 p-3",
                                                disabled ? "cursor-not-allowed" : "cursor-pointer hover:bg-accent/40",
                                            )}
                                        >
                                            <Checkbox
                                                id={inputId}
                                                className="mt-0.5"
                                                checked={explicit || Boolean(includedBy)}
                                                disabled={disabled}
                                                onCheckedChange={(checked) => toggle(id, checked === true)}
                                            />
                                            <span className="min-w-0 space-y-0.5">
                                                <span
                                                    className={cn(
                                                        "block text-sm font-medium",
                                                        disabled && !explicit && !includedBy && "text-muted-foreground",
                                                    )}
                                                >
                                                    {permission.label}
                                                </span>
                                                <span className="block text-xs text-muted-foreground">
                                                    {permission.description}
                                                </span>
                                                {includedBy && (
                                                    <span className="block text-xs text-muted-foreground">
                                                        Included with {includedBy}.
                                                    </span>
                                                )}
                                                {!youHaveIt && canEditRoles && (
                                                    <span className="block text-xs text-muted-foreground">
                                                        You can't grant a permission you don't have.
                                                    </span>
                                                )}
                                            </span>
                                        </label>
                                    </li>
                                );
                            })}
                        </ul>
                    </section>
                );
            })}
        </div>
    );
};

export default Permissions;
