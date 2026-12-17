/**
 * Posts feature: every write in one place.
 */
import type { QueryClient, QueryKey } from "@tanstack/react-query";
import type { AppError } from "@/settings/app/error";
import type { APIError } from "@/shared/types/response";
import { useFeatureMutation, type MutationOverrides } from "@/shared/query/define-mutation";
import { userKeys } from "@/features/user/queries/keys";
import { posts } from "../services/post.service";
import { postKeys } from "../queries/keys";
import type { LikeState, Post, PostCreatePayload, PostWritePayload, RepostState } from "../types";

type Err = AppError<APIError>;

/** Profile post lists of the author, when the caller knows who that is. */
const authorPosts = (username?: string | null): QueryKey[] => (username ? [userKeys.posts(username)] : []);

/** Create a post (one per selected club). `["posts"]` covers lists, media lists and the feed. */
export function useCreatePostMutation(
    authorUsername?: string | null,
    overrides?: MutationOverrides<Post[], Err, PostCreatePayload>,
) {
    return useFeatureMutation(
        {
            mutationFn: (data: PostCreatePayload) => posts.create(data),
            invalidates: () => [postKeys.all(), ...authorPosts(authorUsername)],
        },
        overrides,
    );
}

type DeleteVars = string | { postId: string; reason?: string };

/** Delete a post: pass its id (or {postId, reason} as a club moderator) to `mutate`. */
export function useDeletePostMutation(
    authorUsername?: string | null,
    overrides?: MutationOverrides<unknown, Err, DeleteVars>,
) {
    const idOf = (v: DeleteVars) => (typeof v === "string" ? v : v.postId);
    return useFeatureMutation(
        {
            mutationFn: (v: DeleteVars) =>
                typeof v === "string" ? posts.soft_delete(v) : posts.soft_delete(v.postId, v.reason),
            onSettledCache: (queryClient, _data, v) =>
                queryClient.removeQueries({ queryKey: postKeys.detail(idOf(v)) }),
            invalidates: () => [postKeys.all(), ...authorPosts(authorUsername)],
        },
        overrides,
    );
}

export type ReplyVars = PostWritePayload & { postId: string };

/**
 * Reply to a post (`postId` = the post being answered, any depth). Refreshes
 * open threads (the parent's and ancestors' reply counts change).
 */
export function useReplyMutation(overrides?: MutationOverrides<Post, Err, ReplyVars>) {
    return useFeatureMutation(
        {
            mutationFn: ({ postId, ...data }: ReplyVars) => posts.reply(postId, data),
            invalidates: () => [postKeys.all()],
        },
        overrides,
    );
}

/** Quote a post (optionally into clubs). */
export function useQuoteMutation(
    postId: string,
    authorUsername?: string | null,
    overrides?: MutationOverrides<Post, Err, PostWritePayload & { clubs?: number[] }>,
) {
    return useFeatureMutation(
        {
            mutationFn: (data: PostWritePayload & { clubs?: number[] }) => posts.quote(postId, data),
            invalidates: () => [postKeys.all(), ...authorPosts(authorUsername)],
        },
        overrides,
    );
}

/**
 * Write the server's answer onto every cached copy of the post (feed, lists,
 * threads), so other cards of the same post agree without a refetch.
 */
function patchPostEverywhere(queryClient: QueryClient, postId: string, patch: Partial<Post>) {
    const visit = (value: unknown): unknown => {
        if (Array.isArray(value)) {
            let changed = false;
            const next = value.map((item) => {
                const out = visit(item);
                if (out !== item) changed = true;
                return out;
            });
            return changed ? next : value;
        }
        if (value && typeof value === "object") {
            const obj = value as Record<string, unknown>;
            let changed = false;
            const next: Record<string, unknown> = {};
            for (const [key, child] of Object.entries(obj)) {
                const out = visit(child);
                if (out !== child) changed = true;
                next[key] = out;
            }
            if (obj.id === postId && "like_count" in obj) {
                return { ...next, ...patch };
            }
            return changed ? next : value;
        }
        return value;
    };
    queryClient.setQueriesData({ queryKey: postKeys.all() }, visit);
}

/** Like/unlike. Keep optimistic UI in the component; this keeps the cache right. */
export function useToggleLikeMutation(
    postId: string,
    authorUsername?: string | null,
    overrides?: MutationOverrides<LikeState, Err, void>,
) {
    return useFeatureMutation(
        {
            mutationFn: () => posts.toggleLike(postId),
            onSettledCache: (queryClient, state) => {
                if (state) patchPostEverywhere(queryClient, postId, state);
            },
            invalidates: () => authorPosts(authorUsername),
        },
        overrides,
    );
}

/** Repost (true) or undo it (false). */
export function useRepostMutation(
    postId: string,
    authorUsername?: string | null,
    overrides?: MutationOverrides<RepostState, Err, boolean>,
) {
    return useFeatureMutation(
        {
            mutationFn: (reposted: boolean) => posts.setReposted(postId, reposted),
            onSettledCache: (queryClient, state) => {
                if (state) patchPostEverywhere(queryClient, postId, state);
            },
            invalidates: () => [postKeys.feed(), ...authorPosts(authorUsername)],
        },
        overrides,
    );
}
