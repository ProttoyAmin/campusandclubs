/**
 * Institute feature: every write in one place.
 *
 * MIGRATION TRACK — old hook (still in ../hooks, still used) -> new hook -> callers
 *  useAffiliation().claim -> useClaimAffiliationMutation
 *      features/user/pages/private/profile-settings/affiliations-page.tsx
 */
import type { ClaimAffiliateRequest } from "@campus/api";
import type { AffiliationClaimInput } from "validation/institute";
import type { AppError } from "@/settings/app/error";
import type { ServerError } from "@/settings/api";
import { useFeatureMutation, type MutationOverrides } from "@/shared/query/define-mutation";
import { userKeys } from "@/features/user/queries/keys";
import { institute } from "../services/institute.service";

type Data<F extends (...args: never[]) => unknown> = Awaited<ReturnType<F>>;

/** Claim an affiliation; refreshes the current user and their affiliations. */
export function useClaimAffiliationMutation(
    overrides?: MutationOverrides<
        Data<typeof institute.claim_affiliation>,
        AppError<ServerError>,
        AffiliationClaimInput
    >,
) {
    return useFeatureMutation(
        {
            mutationFn: (data: AffiliationClaimInput) =>
                institute.claim_affiliation(data as unknown as ClaimAffiliateRequest),
            invalidates: () => [userKeys.me(), userKeys.affiliations()],
        },
        overrides,
    );
}
