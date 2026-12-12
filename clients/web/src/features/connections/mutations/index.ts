/**
 * Follow, request and block actions. Each answers with the fresh
 * Relationship, which is written to the cache; profile data (counts,
 * follow_status in lists) and the request lists are refetched.
 */
import type { QueryClient } from "@tanstack/react-query";
import type { Relationship } from "@campus/api";
import type { AppError } from "@/settings/app/error";
import type { ApiErrorBody } from "@/features/auth/types";
import { useFeatureMutation, type MutationOverrides } from "@/shared/query/define-mutation";
import { userKeys } from "@/features/user/queries/keys";
import { connections } from "../services/connections.service";
import { connectionKeys } from "../queries/keys";

type Err = AppError<ApiErrorBody>;
type Overrides<TData, TVars> = MutationOverrides<TData, Err, TVars>;

function storeRelationship(qc: QueryClient, rel: Relationship) {
  qc.setQueryData(connectionKeys.relationship(String(rel.user_id)), rel);
}

/** What any follow/block change can make stale. */
const affected = () => [userKeys.all(), connectionKeys.all()];

/** A mutation on one person (their user id) that returns the Relationship. */
function useRelationshipMutation(
  action: (userId: string) => Promise<Relationship>,
  overrides?: Overrides<Relationship, string>,
) {
  return useFeatureMutation(
    { mutationFn: action, onSettledCache: storeRelationship, invalidates: affected },
    overrides,
  );
}

/** Follow (public) or request (private). */
export const useFollowMutation = (o?: Overrides<Relationship, string>) => useRelationshipMutation(connections.follow, o);
/** Unfollow, or cancel your request. */
export const useUnfollowMutation = (o?: Overrides<Relationship, string>) => useRelationshipMutation(connections.unfollow, o);
export const useRemoveFollowerMutation = (o?: Overrides<Relationship, string>) => useRelationshipMutation(connections.removeFollower, o);
export const useAcceptRequestMutation = (o?: Overrides<Relationship, string>) => useRelationshipMutation(connections.accept, o);
export const useRejectRequestMutation = (o?: Overrides<Relationship, string>) => useRelationshipMutation(connections.reject, o);
export const useBlockMutation = (o?: Overrides<Relationship, string>) => useRelationshipMutation(connections.block, o);
export const useUnblockMutation = (o?: Overrides<Relationship, string>) => useRelationshipMutation(connections.unblock, o);

export function useAcceptAllRequestsMutation(o?: Overrides<{ accepted: number }, void>) {
  return useFeatureMutation({ mutationFn: () => connections.acceptAll(), invalidates: affected }, o);
}
