import type { AppError } from "@/settings/app/error";
import type { APIError } from "@/shared/types/response";
import { useFeatureMutation, type MutationOverrides } from "@/shared/query/define-mutation";
import { club } from "../services/clubs";
import type { ClubRoleUpdatePayload } from "../http/club.http";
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

/** Assign members to an existing role (no hook existed for this yet). */
export function useAssignRoleMutation(
    clubId: string,
    roleId: string,
    slug: string,
    overrides?: MutationOverrides<Data<typeof club.assign_role>, Err, string[]>,
) {
    return useFeatureMutation(
        {
            mutationFn: (userIds: string[]) => club.assign_role(clubId, roleId, userIds),
            invalidates: () => [
                clubKeys.role(clubId, roleId),
                clubKeys.roles(slug),
                clubKeys.members(clubId),
            ],
        },
        overrides,
    );
}
