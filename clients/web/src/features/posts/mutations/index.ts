/**
 * Posts feature: every write in one place.
 *
 * MIGRATION TRACK — old hook (still in ../hooks, still used) -> new hook -> callers
 *  usePosts().create        -> useCreatePostMutation(authorUsername)
 *      components/create.tsx   (its manual ["users", username, "posts"] invalidation moves in here)
 *  usePost(id).softDelete   -> useDeletePostMutation()
 *      features/user/pages/private/posts/post-detail.tsx
 *  usePost(id).postComments -> useCommentOnPostMutation(id)
 *      features/user/pages/private/posts/post-detail.tsx
 *  usePost(id).toggleLike   -> useToggleLikeMutation(id, authorUsername)
 *      features/interactions/components/like.tsx (its manual invalidation moves in here)
 */
import type { QueryKey } from "@tanstack/react-query";
import type { PostCreateInput } from "validation/post";
import type { AppError } from "@/settings/app/error";
import type { APIError } from "@/shared/types/response";
import { useFeatureMutation, type MutationOverrides } from "@/shared/query/define-mutation";
import { userKeys } from "@/features/user/queries/keys";
import { posts } from "../services/post.service";
import { postKeys } from "../queries/keys";

type Err = AppError<APIError>;
type Data<F extends (...args: never[]) => unknown> = Awaited<ReturnType<F>>;

/** Profile post lists of the author, when the caller knows who that is. */
const authorPosts = (username?: string): QueryKey[] => (username ? [userKeys.posts(username)] : []);

/** Create a post. `["posts"]` covers the lists, media lists and the feed. */
export function useCreatePostMutation(
    authorUsername?: string,
    overrides?: MutationOverrides<Data<typeof posts.create>, Err, PostCreateInput>,
) {
    return useFeatureMutation(
        {
            mutationFn: (data: PostCreateInput) => posts.create(data),
            invalidates: () => [postKeys.all(), ...authorPosts(authorUsername)],
        },
        overrides,
    );
}

/** Soft-delete any post: pass its id to `mutate`. */
export function useDeletePostMutation(
    authorUsername?: string,
    overrides?: MutationOverrides<Data<typeof posts.soft_delete>, Err, string>,
) {
    return useFeatureMutation(
        {
            mutationFn: (postId: string) => posts.soft_delete(postId),
            onSettledCache: (queryClient, _data, postId) =>
                queryClient.removeQueries({ queryKey: postKeys.detail(postId) }),
            invalidates: () => [postKeys.all(), ...authorPosts(authorUsername)],
        },
        overrides,
    );
}

type CommentData = Parameters<typeof posts.postComment>[1];

export function useCommentOnPostMutation(
    postId: string,
    overrides?: MutationOverrides<Data<typeof posts.postComment>, Err, CommentData>,
) {
    return useFeatureMutation(
        {
            mutationFn: (data: CommentData) => posts.postComment(postId, data),
            invalidates: () => [postKeys.comments(postId)],
        },
        overrides,
    );
}

/** Like/unlike. Keep optimistic UI in the component; this keeps the cache right. */
export function useToggleLikeMutation(
    postId: string,
    authorUsername?: string,
    overrides?: MutationOverrides<Data<typeof posts.toggleLike>, Err, void>,
) {
    return useFeatureMutation(
        {
            mutationFn: () => posts.toggleLike(postId),
            invalidates: () => [postKeys.detail(postId), ...authorPosts(authorUsername)],
        },
        overrides,
    );
}
