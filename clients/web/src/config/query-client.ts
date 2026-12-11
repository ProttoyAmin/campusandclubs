/**
 * QueryClient ownership
 *
 *   Server  -> `createQueryClient()` once per HTTP request (src/entry.server.tsx).
 *              It is never stored in module state, so two visitors can never
 *              share a cache.
 *   Browser -> `getBrowserQueryClient()`: one client for the tab, created
 *              lazily, the same instance `AppProviders` renders with.
 *   Code    -> components and hooks use `useQueryClient()`; loaders use the
 *              runtime they are given. Nothing else should reach for a client.
 *
 * When the signed-in user changes (logout, login as someone else), call
 * `clearUserCache(queryClient)` so the next user never sees the previous
 * user's data.
 */
import { sessionKeys, ANONYMOUS_SESSION } from "@/features/auth/queries/session";
import {
  QueryClient,
  QueryCache,
  dehydrate,
  HydrationBoundary,
  type DehydratedState,
} from "@tanstack/react-query";
import { isAxiosError } from "axios";
import { AppError } from "@/settings/app/error";

/** HTTP status of a failed request, whether it surfaced as an AppError or a raw AxiosError. */
function errorStatus(error: unknown): number | undefined {
  if (error instanceof AppError) return error.status;
  return isAxiosError(error) ? error.response?.status : undefined;
}
import { AUTH_UNAUTHENTICATED_EVENT } from "@/settings/api/auth-transport";

const isServer = typeof window === "undefined";

export function createQueryClient() {
  const client: QueryClient = new QueryClient({
    queryCache: new QueryCache({
      onError: (error, query) => {
        if (
          errorStatus(error) === 401 &&
          query.queryKey[0] !== sessionKeys.all[0] &&
          client.getQueryData(sessionKeys.all) !== undefined
        ) {
          client.setQueryData(sessionKeys.all, ANONYMOUS_SESSION);
        }
      },
    }),
    defaultOptions: {
      queries: {
        staleTime: 5 * 60 * 1000, // must be > 0 with SSR or the client refetches on hydrate
        retry: (count, error) => {
          const status = errorStatus(error);
          if (status && [401, 403, 404].includes(status)) return false;
          return count < 1;
        },
      },
      mutations: { retry: false },
    },
  });

  // The session ended on the server (signed out elsewhere, revoked, expired):
  // forget this user's data and mark the visitor anonymous. The route guard
  // then sends them to sign in.
  if (!isServer) {
    window.addEventListener(AUTH_UNAUTHENTICATED_EVENT, () => {
      const current = client.getQueryData<{ data?: { authenticated?: boolean } }>(sessionKeys.all);
      if (!current?.data?.authenticated) return;
      clearUserCache(client);
      client.setQueryData(sessionKeys.all, ANONYMOUS_SESSION);
    });
  }

  return client;
}

/* --------------------------------- browser -------------------------------- */

let browserQueryClient: QueryClient | undefined;

/** The tab's single QueryClient. Throws on the server, where it would be shared by every visitor. */
export function getBrowserQueryClient(): QueryClient {
  if (isServer) {
    throw new Error(
      "getBrowserQueryClient() was called on the server. Use useQueryClient() in components/hooks or the loader runtime's queryClient.",
    );
  }
  return (browserQueryClient ??= createQueryClient());
}

/** @deprecated Use `useQueryClient()`. Kept so older imports resolve to the same browser client. */
export const getClientQueryClient = getBrowserQueryClient;

/**
 * Drop every cached query and mutation that belongs to the current user.
 * Call it on logout and before a different user signs in.
 */
export function clearUserCache(queryClient: QueryClient): void {
  queryClient.cancelQueries();
  queryClient.clear();
}

/** @deprecated Use `clearUserCache(useQueryClient())`. */
export function resetClientQueryClient(): void {
  if (browserQueryClient) clearUserCache(browserQueryClient);
}

/* ------------------------------ old pipeline ------------------------------ */

/**
 * @deprecated Only for the old pipeline (server.ts / app.server.tsx /
 * app.client.tsx). In the browser it IS the tab's client. On the server it is
 * a module-level instance shared by all requests, which is exactly the leak
 * the new pipeline removes; do not import it from feature code.
 */
export const queryClient: QueryClient = isServer ? createQueryClient() : getBrowserQueryClient();

export { dehydrate, HydrationBoundary };
export type { DehydratedState };
