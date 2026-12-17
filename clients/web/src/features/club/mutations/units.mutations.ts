/**
 * Unit writes. A change to the tree refetches the unit list; a change to
 * who is in a unit, its lead or a unit role also refetches the club detail,
 * whose `me_unit_permissions` may have changed.
 */
import type { AppError } from "@/settings/app/error";
import type { APIError } from "@/shared/types/response";
import { useFeatureMutation, type MutationOverrides } from "@/shared/query/define-mutation";
import { club } from "../services/clubs";
import { clubKeys } from "../queries/keys";
import type { UnitWrite } from "../types/units";

type Err = AppError<APIError>;
type Data<F extends (...args: never[]) => unknown> = Awaited<ReturnType<F>>;
type Overrides<TData, TVars> = MutationOverrides<TData, Err, TVars>;

const unitKeys = (clubId: string, slug: string) => [clubKeys.units(clubId), clubKeys.detail(slug)];

export function useCreateUnitMutation(
    clubId: string,
    slug: string,
    overrides?: Overrides<Data<typeof club.units.create>, UnitWrite>,
) {
    return useFeatureMutation(
        {
            mutationFn: (data: UnitWrite) => club.units.create(clubId, data),
            invalidates: () => unitKeys(clubId, slug),
        },
        overrides,
    );
}

type UpdateVars = { unitId: number; data: UnitWrite };

export function useUpdateUnitMutation(
    clubId: string,
    slug: string,
    overrides?: Overrides<Data<typeof club.units.update>, UpdateVars>,
) {
    return useFeatureMutation(
        {
            mutationFn: ({ unitId, data }: UpdateVars) => club.units.update(clubId, unitId, data),
            invalidates: () => unitKeys(clubId, slug),
        },
        overrides,
    );
}

export function useArchiveUnitMutation(
    clubId: string,
    slug: string,
    overrides?: Overrides<Data<typeof club.units.archive>, number>,
) {
    return useFeatureMutation(
        {
            mutationFn: (unitId: number) => club.units.archive(clubId, unitId),
            invalidates: () => unitKeys(clubId, slug),
        },
        overrides,
    );
}

type MembersVars = { unitId: number; userIds: string[] };

export function useAddUnitMembersMutation(
    clubId: string,
    slug: string,
    overrides?: Overrides<Data<typeof club.units.addMembers>, MembersVars>,
) {
    return useFeatureMutation(
        {
            mutationFn: ({ unitId, userIds }: MembersVars) => club.units.addMembers(clubId, unitId, userIds),
            invalidates: () => unitKeys(clubId, slug),
        },
        overrides,
    );
}

type MemberVars = { unitId: number; userId: string };

export function useRemoveUnitMemberMutation(
    clubId: string,
    slug: string,
    overrides?: Overrides<void, MemberVars>,
) {
    return useFeatureMutation(
        {
            mutationFn: ({ unitId, userId }: MemberVars) => club.units.removeMember(clubId, unitId, userId),
            invalidates: () => unitKeys(clubId, slug),
        },
        overrides,
    );
}

type LeadVars = { unitId: number; userId: string | null };

export function useSetUnitLeadMutation(
    clubId: string,
    slug: string,
    overrides?: Overrides<Data<typeof club.units.setLead>, LeadVars>,
) {
    return useFeatureMutation(
        {
            mutationFn: ({ unitId, userId }: LeadVars) => club.units.setLead(clubId, unitId, userId),
            invalidates: () => unitKeys(clubId, slug),
        },
        overrides,
    );
}

type UnitRoleVars = { unitId: number; roleId: number | string; userIds: string[] };

export function useAssignUnitRoleMutation(
    clubId: string,
    slug: string,
    overrides?: Overrides<Data<typeof club.units.assignRole>, UnitRoleVars>,
) {
    return useFeatureMutation(
        {
            mutationFn: ({ unitId, roleId, userIds }: UnitRoleVars) =>
                club.units.assignRole(clubId, roleId, unitId, userIds),
            invalidates: () => unitKeys(clubId, slug),
        },
        overrides,
    );
}

export function useUnassignUnitRoleMutation(
    clubId: string,
    slug: string,
    overrides?: Overrides<Data<typeof club.units.unassignRole>, UnitRoleVars>,
) {
    return useFeatureMutation(
        {
            mutationFn: ({ unitId, roleId, userIds }: UnitRoleVars) =>
                club.units.unassignRole(clubId, roleId, unitId, userIds),
            invalidates: () => unitKeys(clubId, slug),
        },
        overrides,
    );
}
