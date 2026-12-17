/**
 * Club admin writes: moderation, leave requests, settings, invites and
 * removing club posts. Each hook declares what it invalidates; components
 * add their toast through `mutate(vars, { onSuccess, onError })`.
 */
import type { AppError } from "@/settings/app/error";
import type { APIError } from "@/shared/types/response";
import { useFeatureMutation, type MutationOverrides } from "@/shared/query/define-mutation";
import { club } from "../services/clubs";
import { clubKeys } from "../queries/keys";
import type {
    ClubJoiningUpdate,
    ClubModulesUpdate,
    ClubPreferencesUpdate,
    ClubProfileUpdate,
    InviteCreatePayload,
    TimeoutPayload,
} from "../types/admin";

type Err = AppError<APIError>;
type Data<F extends (...args: never[]) => unknown> = Awaited<ReturnType<F>>;
type Overrides<TData, TVars> = MutationOverrides<TData, Err, TVars>;

/* ------------------------------- moderation ------------------------------- */

type ReasonVars = { username: string; reason?: string };

const moderationKeys = (clubId: string, username: string) => [
    clubKeys.members(clubId),
    clubKeys.sanctions(clubId),
    clubKeys.memberDetail(clubId, username),
];

export function useKickMemberMutation(clubId: string, overrides?: Overrides<Data<typeof club.admin.kick>, ReasonVars>) {
    return useFeatureMutation(
        {
            mutationFn: ({ username, reason }: ReasonVars) => club.admin.kick(clubId, username, reason),
            invalidates: (_d, { username }) => moderationKeys(clubId, username),
        },
        overrides,
    );
}

export function useBanMemberMutation(clubId: string, overrides?: Overrides<Data<typeof club.admin.ban>, ReasonVars>) {
    return useFeatureMutation(
        {
            mutationFn: ({ username, reason }: ReasonVars) => club.admin.ban(clubId, username, reason),
            invalidates: (_d, { username }) => moderationKeys(clubId, username),
        },
        overrides,
    );
}

export function useUnbanMutation(clubId: string, overrides?: Overrides<Data<typeof club.admin.unban>, string>) {
    return useFeatureMutation(
        {
            mutationFn: (username: string) => club.admin.unban(clubId, username),
            invalidates: () => [clubKeys.sanctions(clubId)],
        },
        overrides,
    );
}

type TimeoutVars = TimeoutPayload & { username: string };

export function useTimeoutMemberMutation(clubId: string, overrides?: Overrides<Data<typeof club.admin.timeout>, TimeoutVars>) {
    return useFeatureMutation(
        {
            mutationFn: ({ username, ...data }: TimeoutVars) => club.admin.timeout(clubId, username, data),
            invalidates: (_d, { username }) => moderationKeys(clubId, username),
        },
        overrides,
    );
}

export function useLiftTimeoutMutation(clubId: string, overrides?: Overrides<Data<typeof club.admin.liftTimeout>, string>) {
    return useFeatureMutation(
        {
            mutationFn: (username: string) => club.admin.liftTimeout(clubId, username),
            invalidates: (_d, username) => moderationKeys(clubId, username),
        },
        overrides,
    );
}

/* ----------------------------- leave requests ----------------------------- */

export function useApproveLeaveMutation(clubId: string, overrides?: Overrides<Data<typeof club.admin.approveLeave>, string>) {
    return useFeatureMutation(
        {
            mutationFn: (leaveId: string) => club.admin.approveLeave(clubId, leaveId),
            invalidates: () => [clubKeys.leaveApplications(clubId), clubKeys.members(clubId)],
        },
        overrides,
    );
}

export function useRejectLeaveMutation(clubId: string, overrides?: Overrides<Data<typeof club.admin.rejectLeave>, string>) {
    return useFeatureMutation(
        {
            mutationFn: (leaveId: string) => club.admin.rejectLeave(clubId, leaveId),
            invalidates: () => [clubKeys.leaveApplications(clubId), clubKeys.members(clubId)],
        },
        overrides,
    );
}

/* -------------------------------- settings -------------------------------- */

export function useUpdatePreferencesMutation(
    clubId: string,
    slug: string,
    overrides?: Overrides<Data<typeof club.admin.updatePreferences>, ClubPreferencesUpdate>,
) {
    return useFeatureMutation(
        {
            mutationFn: (data: ClubPreferencesUpdate) => club.admin.updatePreferences(clubId, data),
            invalidates: () => [clubKeys.settings(clubId), clubKeys.detail(slug)],
        },
        overrides,
    );
}

/** Access, interviews and leave requests switch modules on and off, so like
 * useUpdateModulesMutation everything about the club is refetched. */
export function useUpdateJoiningMutation(
    clubId: string,
    slug: string,
    overrides?: Overrides<Data<typeof club.admin.updateJoining>, ClubJoiningUpdate>,
) {
    return useFeatureMutation(
        {
            mutationFn: (data: ClubJoiningUpdate) => club.admin.updateJoining(clubId, data),
            invalidates: () => [clubKeys.detail(slug), ["club", clubId]],
        },
        overrides,
    );
}

/** Switching modules changes what every permission check answers, so the
 * club detail (me_permissions, modules) and the role catalogue are refetched. */
export function useUpdateModulesMutation(
    clubId: string,
    slug: string,
    overrides?: Overrides<Data<typeof club.admin.updateModules>, ClubModulesUpdate>,
) {
    return useFeatureMutation(
        {
            mutationFn: (data: ClubModulesUpdate) => club.admin.updateModules(clubId, data),
            invalidates: () => [clubKeys.settings(clubId), clubKeys.detail(slug), ["club", clubId]],
        },
        overrides,
    );
}

export function useUpdateProfileMutation(
    clubId: string,
    slug: string,
    overrides?: Overrides<Data<typeof club.admin.updateProfile>, ClubProfileUpdate>,
) {
    return useFeatureMutation(
        {
            mutationFn: (data: ClubProfileUpdate) => club.admin.updateProfile(clubId, data),
            invalidates: () => [clubKeys.settings(clubId), clubKeys.detail(slug), clubKeys.list()],
        },
        overrides,
    );
}

export function useUpdateStatusMutation(
    clubId: string,
    slug: string,
    overrides?: Overrides<Data<typeof club.admin.updateStatus>, "active" | "paused">,
) {
    return useFeatureMutation(
        {
            mutationFn: (status: "active" | "paused") => club.admin.updateStatus(clubId, status),
            invalidates: () => [clubKeys.settings(clubId), clubKeys.detail(slug)],
        },
        overrides,
    );
}

type MediaVars = { kind: "avatar" | "banner"; file: File };

export function useUploadClubMediaMutation(
    clubId: string,
    slug: string,
    overrides?: Overrides<Data<typeof club.admin.uploadMedia>, MediaVars>,
) {
    return useFeatureMutation(
        {
            mutationFn: ({ kind, file }: MediaVars) => club.admin.uploadMedia(clubId, kind, file),
            invalidates: () => [clubKeys.settings(clubId), clubKeys.detail(slug)],
        },
        overrides,
    );
}

export function useClearClubMediaMutation(
    clubId: string,
    slug: string,
    overrides?: Overrides<Data<typeof club.admin.clearMedia>, "avatar" | "banner">,
) {
    return useFeatureMutation(
        {
            mutationFn: (kind: "avatar" | "banner") => club.admin.clearMedia(clubId, kind),
            invalidates: () => [clubKeys.settings(clubId), clubKeys.detail(slug)],
        },
        overrides,
    );
}

/* --------------------------------- invites -------------------------------- */

/** Create an invite with details (expiry, max uses, message, role). */
export function useCreateDetailedInviteMutation(
    clubId: string,
    overrides?: Overrides<Data<typeof club.admin.createInvite>, InviteCreatePayload>,
) {
    return useFeatureMutation(
        {
            mutationFn: (data: InviteCreatePayload) => club.admin.createInvite(clubId, data),
            invalidates: () => [clubKeys.invites(clubId)],
        },
        overrides,
    );
}

/* ---------------------------------- posts --------------------------------- */

type RemovePostVars = { postId: string; reason?: string };

/** Remove a club post (author, or posts.manage with a reason). */
export function useRemoveClubPostMutation(
    clubId: string,
    slug?: string,
    overrides?: Overrides<Data<typeof club.admin.removePost>, RemovePostVars>,
) {
    return useFeatureMutation(
        {
            mutationFn: ({ postId, reason }: RemovePostVars) => club.admin.removePost(clubId, postId, reason),
            invalidates: () => [["posts"], ...(slug ? [[...clubKeys.detail(slug), "posts"]] : [])],
        },
        overrides,
    );
}
