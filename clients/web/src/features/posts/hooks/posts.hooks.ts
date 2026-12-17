import { useInfiniteQuery, useQuery } from "@tanstack/react-query";
import { posts } from "../services/post.service";
import { postKeys } from "../queries/keys";

export const usePosts = (params?: Record<string, unknown>) => {
  const list = useQuery({
    queryKey: postKeys.all(),
    queryFn: () => posts.list(params || {}),
  });

  const listWithMedia = useQuery({
    queryKey: postKeys.media("True"),
    queryFn: () => posts.list_with_media(),
  });

  const listWithoutMedia = useQuery({
    queryKey: postKeys.media("False"),
    queryFn: () => posts.list_without_media(),
  });

  return { list, listWithMedia, listWithoutMedia };
};

/**
 * The post as a thread (GET /posts/<id>/). Each page is {ancestors, post,
 * replies}; the first page's ancestors/post are the ones to show, and the
 * replies of every page are concatenated (`fetchNextPage` loads more).
 */
export const usePost = (id: string) => {
  const thread = useInfiniteQuery({
    queryKey: postKeys.detail(id),
    queryFn: ({ pageParam }) => posts.thread(id, pageParam),
    initialPageParam: 1,
    getNextPageParam: (last, _all, pageParam) => (last.replies.next ? pageParam + 1 : undefined),
    enabled: !!id,
  });
  const first = thread.data?.pages[0];
  return {
    thread,
    ancestors: first?.ancestors ?? [],
    post: first?.post,
    replies: thread.data?.pages.flatMap((page) => page.replies.results) ?? [],
    replyCount: first?.replies.count ?? 0,
  };
};

export const useFeed = () => {
  const feed = useQuery({
    queryKey: postKeys.feed(),
    queryFn: () => posts.feed(),
  });
  return { feed };
};

export type ActivityTab = "likes" | "reposts" | "quotes";

/** One tab of the post activity page, paged ("load more"). */
export const usePostPeople = (id: string, tab: "likes" | "reposts") =>
  useInfiniteQuery({
    queryKey: postKeys.activity(id, tab),
    queryFn: ({ pageParam }) => (tab === "likes" ? posts.likers(id, pageParam) : posts.reposters(id, pageParam)),
    initialPageParam: 1,
    getNextPageParam: (last, _all, pageParam) => (last.next ? pageParam + 1 : undefined),
    enabled: !!id,
  });

export const usePostQuotes = (id: string, enabled = true) =>
  useInfiniteQuery({
    queryKey: postKeys.activity(id, "quotes"),
    queryFn: ({ pageParam }) => posts.quotes(id, pageParam),
    initialPageParam: 1,
    getNextPageParam: (last, _all, pageParam) => (last.next ? pageParam + 1 : undefined),
    enabled: !!id && enabled,
  });
