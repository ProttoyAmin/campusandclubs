/**
 * Activities feature (follow graph): every write in one place.
 *
 * The old hooks were factories (`toggleFollow(userId)` returned a new
 * useMutation, i.e. a hook created inside a function). These are plain hooks;
 * the user is a variable, so one hook handles any user.
 *
 * MIGRATION TRACK — old hook (still in ../hooks, still used) -> new hook -> callers
 *  useConnections().toggleFollow(userId)   -> useToggleFollowMutation(), mutate({ userId, username })
 *      features/user/components/actions/follow-button.tsx (its manual invalidations move in here)
 *      features/interactions/components/send.tsx
 *  useConnections().acceptRequest(userId)  -> useAcceptFollowRequestMutation(), mutate(userId)
 *  useConnections().rejectRequest(userId)  -> useRejectFollowRequestMutation(), mutate(userId)
 *      features/activities/components/follow-accept.tsx
 *      features/notifications/components/follow-request-verb.tsx
 *  useConnections().removeFollower(userId) -> useRemoveFollowerMutation(), mutate(userId)
 *  useConnections().blockUser(userId)      -> useBlockUserMutation(), mutate(userId)
 *  useConnections().unblockUser(userId)    -> useUnblockUserMutation(), mutate(userId)
 */
import type { AppError } from "@/settings/app/error";
import type { APIError } from "@/shared/types/response";
import { useFeatureMutation, type MutationOverrides } from "@/shared/query/define-mutation";
import { activityService } from "../services/activity.service";
import { activityKeys, externalKeys } from "../queries/keys";

type Err = AppError<APIError>;
type Data<F extends (...args: never[]) => unknown> = Awaited<ReturnType<F>>;
type Target = { userId: string; username?: string };

export function useToggleFollowMutation(
    overrides?: MutationOverrides<Data<typeof activityService.toggleFollow>, Err, Target>,
) {
    return useFeatureMutation(
        {
            mutationFn: ({ userId }: Target) => activityService.toggleFollow(userId),
            invalidates: (_data, { userId, username }) => [
                activityKeys.followers(userId),
                activityKeys.following(userId),
                ...(username ? [externalKeys.user(username)] : []),
            ],
        },
        overrides,
    );
}

export function useAcceptFollowRequestMutation(
    overrides?: MutationOverrides<Data<typeof activityService.acceptRequest>, Err, string>,
) {
    return useFeatureMutation(
        {
            mutationFn: (userId: string) => activityService.acceptRequest(userId),
            invalidates: () => [
                activityKeys.requests(),
                activityKeys.followersAll(),
                externalKeys.notifications(),
            ],
        },
        overrides,
    );
}

export function useRejectFollowRequestMutation(
    overrides?: MutationOverrides<Data<typeof activityService.rejectRequest>, Err, string>,
) {
    return useFeatureMutation(
        {
            mutationFn: (userId: string) => activityService.rejectRequest(userId),
            invalidates: () => [activityKeys.requests(), externalKeys.notifications()],
        },
        overrides,
    );
}

/** Your own followers list changes; your id isn't known here, so every list refreshes. */
export function useRemoveFollowerMutation(
    overrides?: MutationOverrides<Data<typeof activityService.removeFollower>, Err, string>,
) {
    return useFeatureMutation(
        {
            mutationFn: (userId: string) => activityService.removeFollower(userId),
            invalidates: () => [activityKeys.followersAll(), activityKeys.followingAll()],
        },
        overrides,
    );
}

export function useBlockUserMutation(
    overrides?: MutationOverrides<Data<typeof activityService.blockUser>, Err, string>,
) {
    return useFeatureMutation(
        {
            mutationFn: (userId: string) => activityService.blockUser(userId),
            invalidates: () => [
                activityKeys.blocked(),
                activityKeys.followersAll(),
                activityKeys.followingAll(),
            ],
        },
        overrides,
    );
}

export function useUnblockUserMutation(
    overrides?: MutationOverrides<Data<typeof activityService.unblockUser>, Err, string>,
) {
    return useFeatureMutation(
        {
            mutationFn: (userId: string) => activityService.unblockUser(userId),
            invalidates: () => [activityKeys.blocked()],
        },
        overrides,
    );
}
