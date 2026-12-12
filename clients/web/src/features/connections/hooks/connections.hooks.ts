import { useInfiniteQuery, useQuery } from "@tanstack/react-query";
import { connections } from "../services/connections.service";
import { connectionKeys } from "../queries/keys";

type Page<T> = { results: T[]; next: string | null; count: number };

/** Page number of `next` (DRF gives a full URL), or undefined on the last page. */
function nextPage<T>(last: Page<T>, all: Page<T>[]) {
  return last.next ? all.length + 1 : undefined;
}

/** Infinite list over a paged endpoint; `items` is every loaded row. */
function usePaged<T>(key: readonly unknown[], fetch: (page: number) => Promise<Page<T>>, enabled = true) {
  const query = useInfiniteQuery({
    queryKey: key,
    queryFn: ({ pageParam }) => fetch(pageParam),
    initialPageParam: 1,
    getNextPageParam: nextPage<T>,
    enabled,
  });
  const items = query.data?.pages.flatMap((p) => p.results) ?? [];
  const count = query.data?.pages[0]?.count ?? 0;
  return { ...query, items, count };
}

/** You ↔ them. Pass `enabled: false` when the page already has the state. */
export function useRelationship(userId: string | undefined, enabled = true) {
  return useQuery({
    queryKey: connectionKeys.relationship(userId ?? ""),
    queryFn: () => connections.relationship(userId!),
    enabled: !!userId && enabled,
  });
}

export function useFollowers(userId: string, search = "", enabled = true) {
  return usePaged(connectionKeys.followers(userId, search),
    (page) => connections.followers(userId, { page, search: search || undefined }), enabled);
}

export function useFollowing(userId: string, search = "", enabled = true) {
  return usePaged(connectionKeys.following(userId, search),
    (page) => connections.following(userId, { page, search: search || undefined }), enabled);
}

export function useMutualFollowers(userId: string, enabled = true) {
  return usePaged(connectionKeys.mutual(userId), (page) => connections.mutual(userId, { page }), enabled);
}

export function useFollowSuggestions() {
  return usePaged(connectionKeys.suggestions(), (page) => connections.suggestions({ page }));
}

/** Requests waiting for you. */
export function useFollowRequests() {
  return usePaged(connectionKeys.received(), (page) => connections.requests({ page }));
}

/** Requests you sent. */
export function useSentFollowRequests(enabled = true) {
  return usePaged(connectionKeys.sent(), (page) => connections.sentRequests({ page }), enabled);
}
