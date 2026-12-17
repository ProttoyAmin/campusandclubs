import type { AppError } from "@/settings/app/error";
import type { APIError } from "@/shared/types/response";
import { useFeatureMutation, type MutationOverrides } from "@/shared/query/define-mutation";
import { club } from "../services/clubs";
import type { ApplicationCreateRequest, ClubCreatePayload, ClubSettingsUpdate } from "@/features/club/types";
import type { ClubJoinErrorResponse } from "../types/club-join";
import { clubKeys, externalKeys } from "../queries/keys";

type Err = AppError<APIError>;
type Overrides<TData, TVars, TError = Err> = MutationOverrides<TData, TError, TVars>;
type Data<F extends (...args: never[]) => unknown> = Awaited<ReturnType<F>>;

/* --------------------------------- create -------------------------------- */

/** Create a club. Replaces `useClubs().create`. */
export function useCreateClubMutation(
    overrides?: Overrides<Data<typeof club.create>, ClubCreatePayload>,
) {
    return useFeatureMutation(
        {
            mutationFn: (data: ClubCreatePayload) => club.create(data),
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
    overrides?: Overrides<Data<typeof club.update>, ClubSettingsUpdate>,
) {
    return useFeatureMutation(
        {
            mutationFn: (data: ClubSettingsUpdate) => club.update(clubId, data),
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
