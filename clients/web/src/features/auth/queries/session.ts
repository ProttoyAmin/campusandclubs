import { queryOptions } from "@tanstack/react-query";
import { authentication, ANONYMOUS_SESSION } from "../services/authentication";
import { authKeys } from "./keys";

export { ANONYMOUS_SESSION };

export const sessionKeys = { all: authKeys.session };

/** The signed-in state. Every auth step writes its result here. */
export const sessionQueryOptions = queryOptions({
    queryKey: authKeys.session,
    queryFn: () => authentication.check_session(),
    staleTime: 5 * 60 * 1000,
    retry: false,
});
