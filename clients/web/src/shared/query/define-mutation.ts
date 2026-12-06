import {
    useMutation,
    useQueryClient,
    type QueryClient,
    type QueryKey,
    type UseMutationOptions,
} from "@tanstack/react-query";

/**
 * Options a component may still pass to a feature mutation hook.
 * `mutationFn` is owned by the feature; callbacks are added on top of the
 * feature's own cache work, never instead of it.
 */
export type MutationOverrides<TData, TError, TVars> = Omit<
    UseMutationOptions<TData, TError, TVars>,
    "mutationFn"
>;

/** Which cached queries a successful write makes stale. */
export type Invalidates<TData, TVars> = (
    data: TData,
    variables: TVars,
) => QueryKey[];

/**
 * The one way feature mutations are built.
 *
 * - Uses `useQueryClient()`, so it always talks to the QueryClient the app is
 *   rendering with (never an imported singleton).
 * - Declares, next to the write, every query key it invalidates.
 * - Runs the feature's invalidation first, then the caller's `onSuccess`.
 */
export function useFeatureMutation<TData, TError, TVars = void>(
    config: {
        mutationFn: (variables: TVars) => Promise<TData>;
        invalidates?: Invalidates<TData, TVars>;
        /** Extra cache work beyond invalidation (setQueryData, removeQueries...). */
        onSettledCache?: (queryClient: QueryClient, data: TData, variables: TVars) => void;
    },
    overrides: MutationOverrides<TData, TError, TVars> = {},
) {
    const queryClient = useQueryClient();
    const { onSuccess, ...rest } = overrides;

    return useMutation<TData, TError, TVars>({
        ...rest,
        mutationFn: config.mutationFn,
        onSuccess: async (...args) => {
            const [data, variables] = args;
            config.onSettledCache?.(queryClient, data, variables);
            const keys = config.invalidates?.(data, variables) ?? [];
            await Promise.all(keys.map((queryKey) => queryClient.invalidateQueries({ queryKey })));
            return onSuccess?.(...args);
        },
    });
}
