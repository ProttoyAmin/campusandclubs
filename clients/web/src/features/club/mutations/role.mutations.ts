import { useMutation, useQueryClient } from "@tanstack/react-query";
import type { UserMinimal } from "@campus/api";
import type { AppError } from "@/settings/app/error";
import type { APIError } from "@/shared/types/response";
import { useFeatureMutation, type MutationOverrides } from "@/shared/query/define-mutation";
import { club } from "../services/clubs";
import type { ClubRolesResponse, ClubRoleUpdatePayload } from "@/features/club/types";
import type { ClubMembershipResponse, Member, RoleDetails } from "../http/membership.http";
import { clubKeys } from "../queries/keys";

type Err = AppError<APIError>;
type Data<F extends (...args: never[]) => unknown> = Awaited<ReturnType<F>>;

type CreateRoleVars = { payload: ClubRoleUpdatePayload; userIds: string[] };
type CreateRoleResult = { role: Data<typeof club.create_role>; assignError: unknown };

/**
 * Create a role, then assign the picked members. The role is kept even if
 * assigning fails; `assignError` says why. Replaces `useCreateRole`.
 */
export function useCreateRoleMutation(
    clubId: string,
    slug: string,
    overrides?: MutationOverrides<CreateRoleResult, Err, CreateRoleVars>,
) {
    return useFeatureMutation(
        {
            mutationFn: async ({ payload, userIds }: CreateRoleVars) => {
                const role = await club.create_role(clubId, payload);
                let assignError: unknown = null;
                if (userIds.length > 0) {
                    try {
                        await club.assign_role(clubId, role.id, userIds);
                    } catch (error) {
                        assignError = error;
                    }
                }
                return { role, assignError };
            },
            invalidates: () => [clubKeys.roles(slug), clubKeys.members(clubId)],
        },
        overrides,
    );
}

/** Update a role. Replaces `useUpdateRole`. */
export function useUpdateRoleMutation(
    clubId: string,
    roleId: string,
    slug: string,
    overrides?: MutationOverrides<Data<typeof club.update_role>, Err, ClubRoleUpdatePayload>,
) {
    return useFeatureMutation(
        {
            mutationFn: (data: ClubRoleUpdatePayload) => club.update_role(clubId, roleId, data),
            invalidates: () => [clubKeys.role(clubId, roleId), clubKeys.roles(slug)],
        },
        overrides,
    );
}

type RoleDetailCache = Awaited<ReturnType<typeof club.role>>;
type AssignSnapshot = {
    role?: RoleDetailCache;
    roles?: ClubRolesResponse;
    members?: ClubMembershipResponse;
};

/**
 * Give an existing role to members, updating the UI before the server answers:
 * the role's member list and count, the roles sidebar count, and each
 * member's roles in the members table. Rolled back if the request fails, and
 * refetched either way so the caches end up as the server has them.
 *
 * Takes whole members (for their names and avatars); members who already
 * hold the role are skipped.
 */
export function useAssignRoleMutation(
    clubId: string,
    roleId: string,
    slug: string,
    overrides: MutationOverrides<Data<typeof club.assign_role>, Err, Member[]> = {},
) {
    const queryClient = useQueryClient();
    const roleKey = clubKeys.role(clubId, roleId);
    const rolesKey = clubKeys.roles(slug);
    const membersKey = clubKeys.members(clubId);
    const { onMutate, onError, onSettled, ...rest } = overrides;

    return useMutation<Data<typeof club.assign_role>, Err, Member[], AssignSnapshot>({
        ...rest,
        mutationFn: (members) => club.assign_role(clubId, roleId, members.map((m) => m.user_id)),
        onMutate: async (members, context) => {
            await Promise.all([roleKey, rolesKey, membersKey].map((queryKey) => queryClient.cancelQueries({ queryKey })));
            const snapshot: AssignSnapshot = {
                role: queryClient.getQueryData<RoleDetailCache>(roleKey),
                roles: queryClient.getQueryData<ClubRolesResponse>(rolesKey),
                members: queryClient.getQueryData<ClubMembershipResponse>(membersKey),
            };

            const role = snapshot.role?.data?.data;
            const holders = new Set((role?.memberships ?? []).map((m) => String(m.member.id)));
            const added = members.filter((m) => !holders.has(String(m.user_id)));
            const addedUserIds = new Set(added.map((m) => String(m.user_id)));

            if (snapshot.role && role) {
                queryClient.setQueryData<RoleDetailCache>(roleKey, {
                    ...snapshot.role,
                    data: {
                        ...snapshot.role.data,
                        data: {
                            ...role,
                            user_count: role.user_count + added.length,
                            memberships: [
                                ...role.memberships,
                                ...added.map((m) => ({
                                    id: Number(m.id),
                                    member: { id: m.user_id, username: m.username, avatar: m.avatar ?? "" } as UserMinimal,
                                })),
                            ],
                        },
                    },
                });
            }
            if (snapshot.roles) {
                queryClient.setQueryData<ClubRolesResponse>(rolesKey, {
                    ...snapshot.roles,
                    roles: snapshot.roles.roles.map((r) =>
                        r.id === roleId ? { ...r, user_count: r.user_count + added.length } : r),
                });
            }
            if (snapshot.members && role) {
                const details: RoleDetails = {
                    id: role.id, name: role.name, rank: role.rank, is_default: role.is_default,
                    color: role.color, user_count: role.user_count + added.length,
                    permissions: {} as RoleDetails["permissions"],
                };
                queryClient.setQueryData<ClubMembershipResponse>(membersKey, {
                    ...snapshot.members,
                    results: {
                        ...snapshot.members.results,
                        members: snapshot.members.results.members.map((m) =>
                            addedUserIds.has(String(m.user_id))
                                ? {
                                    ...m,
                                    roles: [...m.roles, role.id],
                                    role_names: [...m.role_names, role.name],
                                    role_details: [...m.role_details, details],
                                }
                                : m),
                    },
                });
            }
            await onMutate?.(members, context);
            return snapshot;
        },
        onError: (error, members, snapshot, context) => {
            if (snapshot?.role) queryClient.setQueryData(roleKey, snapshot.role);
            if (snapshot?.roles) queryClient.setQueryData(rolesKey, snapshot.roles);
            if (snapshot?.members) queryClient.setQueryData(membersKey, snapshot.members);
            return onError?.(error, members, snapshot, context);
        },
        onSettled: async (data, error, members, snapshot, context) => {
            await Promise.all([roleKey, rolesKey, membersKey].map((queryKey) =>
                queryClient.invalidateQueries({ queryKey })));
            return onSettled?.(data, error, members, snapshot, context);
        },
    });
}

/**
 * Take an existing role away from members (by user id), updating the role's
 * member list, the sidebar count and the members table at once. Rolled back
 * if the request fails; refetched either way.
 */
export function useUnassignRoleMutation(
    clubId: string,
    roleId: string,
    slug: string,
    overrides: MutationOverrides<Data<typeof club.unassign_role>, Err, string[]> = {},
) {
    const queryClient = useQueryClient();
    const roleKey = clubKeys.role(clubId, roleId);
    const rolesKey = clubKeys.roles(slug);
    const membersKey = clubKeys.members(clubId);
    const { onMutate, onError, onSettled, ...rest } = overrides;

    return useMutation<Data<typeof club.unassign_role>, Err, string[], AssignSnapshot>({
        ...rest,
        mutationFn: (userIds) => club.unassign_role(clubId, roleId, userIds),
        onMutate: async (userIds, context) => {
            await Promise.all([roleKey, rolesKey, membersKey].map((queryKey) => queryClient.cancelQueries({ queryKey })));
            const snapshot: AssignSnapshot = {
                role: queryClient.getQueryData<RoleDetailCache>(roleKey),
                roles: queryClient.getQueryData<ClubRolesResponse>(rolesKey),
                members: queryClient.getQueryData<ClubMembershipResponse>(membersKey),
            };
            const gone = new Set(userIds.map(String));
            const role = snapshot.role?.data?.data;
            const removedCount = (role?.memberships ?? []).filter((m) => gone.has(String(m.member.id))).length;

            if (snapshot.role && role) {
                queryClient.setQueryData<RoleDetailCache>(roleKey, {
                    ...snapshot.role,
                    data: {
                        ...snapshot.role.data,
                        data: {
                            ...role,
                            user_count: Math.max(0, role.user_count - removedCount),
                            memberships: role.memberships.filter((m) => !gone.has(String(m.member.id))),
                        },
                    },
                });
            }
            if (snapshot.roles) {
                queryClient.setQueryData<ClubRolesResponse>(rolesKey, {
                    ...snapshot.roles,
                    roles: snapshot.roles.roles.map((r) =>
                        r.id === roleId ? { ...r, user_count: Math.max(0, r.user_count - removedCount) } : r),
                });
            }
            if (snapshot.members) {
                queryClient.setQueryData<ClubMembershipResponse>(membersKey, {
                    ...snapshot.members,
                    results: {
                        ...snapshot.members.results,
                        members: snapshot.members.results.members.map((m) =>
                            gone.has(String(m.user_id))
                                ? {
                                    ...m,
                                    roles: m.roles.filter((id) => String(id) !== String(roleId)),
                                    role_names: m.role_details
                                        .filter((d) => String(d.id) !== String(roleId)).map((d) => d.name),
                                    role_details: m.role_details.filter((d) => String(d.id) !== String(roleId)),
                                }
                                : m),
                    },
                });
            }
            await onMutate?.(userIds, context);
            return snapshot;
        },
        onError: (error, userIds, snapshot, context) => {
            if (snapshot?.role) queryClient.setQueryData(roleKey, snapshot.role);
            if (snapshot?.roles) queryClient.setQueryData(rolesKey, snapshot.roles);
            if (snapshot?.members) queryClient.setQueryData(membersKey, snapshot.members);
            return onError?.(error, userIds, snapshot, context);
        },
        onSettled: async (data, error, userIds, snapshot, context) => {
            await Promise.all([roleKey, rolesKey, membersKey].map((queryKey) =>
                queryClient.invalidateQueries({ queryKey })));
            return onSettled?.(data, error, userIds, snapshot, context);
        },
    });
}
