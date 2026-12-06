import type { ClubCreateRequestWritable, PatchedClubDetailRequest } from "@campus/api";
import type { Scope } from "validation/club";
import type { AppError } from "@/settings/app/error";
import type { APIError } from "@/shared/types/response";
import { useFeatureMutation, type MutationOverrides } from "@/shared/query/define-mutation";
import { club } from "../services/clubs";
import type { ApplicationCreateRequest, ClubPrivacyUpdate } from "../http/club.http";
import type { ClubJoinErrorResponse } from "../types/club-join";
import { clubKeys, externalKeys } from "../queries/keys";

type Err = AppError<APIError>;
type Overrides<TData, TVars, TError = Err> = MutationOverrides<TData, TError, TVars>;
type Data<F extends (...args: never[]) => unknown> = Awaited<ReturnType<F>>;

/* --------------------------------- create -------------------------------- */

/** Create a club. Replaces `useClubs().create`. */
export function useCreateClubMutation(
    overrides?: Overrides<Data<typeof club.create>, ClubCreateRequestWritable>,
) {
    return useFeatureMutation(
        {
            mutationFn: (data: ClubCreateRequestWritable) => club.create(data),
            invalidates: () => [clubKeys.list(), externalKeys.me()],
        },
        overrides,
    );
}

/* --------------------------------- update -------------------------------- */

/** Update club details. Replaces `useUpdateClub(slug).update(id)`. */
export function useUpdateClubMutation(
    clubId: string,
    slug: string,
    overrides?: Overrides<Data<typeof club.update>, PatchedClubDetailRequest>,
) {
    return useFeatureMutation(
        {
            mutationFn: (data: PatchedClubDetailRequest) => club.update(clubId, data),
            invalidates: () => [clubKeys.detail(slug)],
        },
        overrides,
    );
}

type PrivacyVars = ClubPrivacyUpdate;

/** Replaces `useUpdateClub(slug).updatePrivacyJoinMode(id)`. */
export function useUpdateClubPrivacyMutation(
    clubId: string,
    slug: string,
    overrides?: Overrides<Data<typeof club.updatePrivacy>, PrivacyVars>,
) {
    return useFeatureMutation(
        {
            mutationFn: (data: PrivacyVars) => club.updatePrivacy(clubId, data),
            invalidates: () => [clubKeys.detail(slug)],
        },
        overrides,
    );
}

type ScopeVars = { scope: Scope };

/** Replaces `useUpdateClub(slug).updateScope(id)`. */
export function useUpdateClubScopeMutation(
    clubId: string,
    slug: string,
    overrides?: Overrides<Data<typeof club.updateScope>, ScopeVars>,
) {
    return useFeatureMutation(
        {
            mutationFn: (data: ScopeVars) => club.updateScope(clubId, data),
            invalidates: () => [clubKeys.detail(slug)],
        },
        overrides,
    );
}

/* ------------------------------- membership ------------------------------ */

/** Replaces `useJoin(id, slug)`. Also refreshes the current user (their clubs). */
export function useJoinClubMutation(
    clubId: string,
    slug: string,
    overrides?: Overrides<Data<typeof club.join>, void, AppError<ClubJoinErrorResponse>>,
) {
    return useFeatureMutation(
        {
            mutationFn: () => club.join(clubId),
            invalidates: () => [clubKeys.detail(slug), externalKeys.me()],
        },
        overrides,
    );
}

/** Replaces `useUpdateClub(slug).leave(id)`. Also refreshes the current user. */
export function useLeaveClubMutation(
    clubId: string,
    slug: string,
    overrides?: Overrides<Data<typeof club.leave>, void>,
) {
    return useFeatureMutation(
        {
            mutationFn: () => club.leave(clubId),
            invalidates: () => [clubKeys.detail(slug), externalKeys.me()],
        },
        overrides,
    );
}

/** Replaces `useApplyToClub(id, slug)`. */
export function useApplyToClubMutation(
    clubId: string,
    slug: string,
    overrides?: Overrides<Data<typeof club.apply>, ApplicationCreateRequest>,
) {
    return useFeatureMutation(
        {
            mutationFn: (data: ApplicationCreateRequest) => club.apply(clubId, data),
            invalidates: () => [clubKeys.detail(slug), clubKeys.applications(clubId)],
        },
        overrides,
    );
}

/* --------------------------------- delete -------------------------------- */

/** Replaces `useWithdraw(id, applicationId, slug)`. */
export function useWithdrawApplicationMutation(
    clubId: string,
    slug: string,
    overrides?: Overrides<Data<typeof club.withdrawApplication>, string>,
) {
    return useFeatureMutation(
        {
            // applicationId is a variable, so one hook serves any application.
            mutationFn: (applicationId: string) => club.withdrawApplication(clubId, applicationId),
            invalidates: () => [clubKeys.detail(slug), clubKeys.applications(clubId)],
        },
        overrides,
    );
}
