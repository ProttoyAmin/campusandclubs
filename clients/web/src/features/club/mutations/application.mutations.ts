import type { AppError } from "@/settings/app/error";
import type { APIError } from "@/shared/types/response";
import { useFeatureMutation, type MutationOverrides } from "@/shared/query/define-mutation";
import { club } from "../services/clubs";
import { clubKeys } from "../queries/keys";
import type { ApplicationReviewPayload } from "../http/applications.http";

type Err = AppError<APIError>;
type Data<F extends (...args: never[]) => unknown> = Awaited<ReturnType<F>>;
const applications = club.application;

/** Approve one application. Replaces `useApplication(clubId).approve(id)`. */
export function useApproveApplicationMutation(
    clubId: string,
    overrides?: MutationOverrides<Data<typeof applications.approve>, Err, string>,
) {
    return useFeatureMutation(
        {
            mutationFn: (applicationId: string) => applications.approve(clubId, applicationId),
            invalidates: (_data, applicationId) => [
                clubKeys.applications(clubId),
                clubKeys.application(clubId, applicationId),
                clubKeys.members(clubId),
            ],
        },
        overrides,
    );
}

/** Reject one application. Replaces `useApplication(clubId).reject(id)`. */
export function useRejectApplicationMutation(
    clubId: string,
    overrides?: MutationOverrides<Data<typeof applications.reject>, Err, string>,
) {
    return useFeatureMutation(
        {
            mutationFn: (applicationId: string) => applications.reject(clubId, applicationId),
            invalidates: (_data, applicationId) => [
                clubKeys.applications(clubId),
                clubKeys.application(clubId, applicationId),
            ],
        },
        overrides,
    );
}

/** Approve, interview or reject many applications (POST applications/review/).
 * Approving can also place the new members in units, so members, units and
 * the club detail are refetched too. */
export function useReviewApplicationsMutation(
    clubId: string,
    overrides?: MutationOverrides<Data<typeof applications.review>, Err, ApplicationReviewPayload>,
) {
    return useFeatureMutation(
        {
            mutationFn: (data: ApplicationReviewPayload) => applications.review(clubId, data),
            // Deciding the last waiting application of a club that no longer
            // joins by application turns the Applications module off, so the
            // role catalogue and settings (["club", clubId]) are refetched too.
            invalidates: () => [
                clubKeys.applications(clubId),
                clubKeys.members(clubId),
                ["club", clubId],
            ],
        },
        overrides,
    );
}

/** Replaces `useApplicationBulkActions(clubId).bulkApplicationsApprove`. */
export function useBulkApproveApplicationsMutation(
    clubId: string,
    overrides?: MutationOverrides<Data<typeof applications.bulkApplicationsApprove>, Err, string[]>,
) {
    return useFeatureMutation(
        {
            mutationFn: (ids: string[]) => applications.bulkApplicationsApprove(clubId, ids),
            invalidates: () => [clubKeys.applications(clubId), clubKeys.members(clubId)],
        },
        overrides,
    );
}

/** Replaces `useApplicationBulkActions(clubId).bulkApplicationsReject`. */
export function useBulkRejectApplicationsMutation(
    clubId: string,
    overrides?: MutationOverrides<Data<typeof applications.bulkApplicationsReject>, Err, string[]>,
) {
    return useFeatureMutation(
        {
            mutationFn: (ids: string[]) => applications.bulkApplicationsReject(clubId, ids),
            invalidates: () => [clubKeys.applications(clubId)],
        },
        overrides,
    );
}

type FormData = Parameters<typeof applications.create_application_form>[1];

/** Replaces `useApplication(clubId).createApplicationForm()`. */
export function useCreateApplicationFormMutation(
    clubId: string,
    overrides?: MutationOverrides<Data<typeof applications.create_application_form>, Err, FormData>,
) {
    return useFeatureMutation(
        {
            mutationFn: (data: FormData) => applications.create_application_form(clubId, data),
            invalidates: () => [clubKeys.applicationForms(clubId)],
        },
        overrides,
    );
}
