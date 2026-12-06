import type { Location } from "react-router-dom";

/**
 * Remembers the pathname the user was on before the current one, so the back
 * button can tell "came from a sibling in this branch" apart from "came from
 * the feed / another page". Browser-only.
 */
let current: { key: string; pathname: string } | null = null;
let previous: string | null = null;

export function getPreviousPathname(): string | null {
    return previous;
}

/** True when the browser history has an earlier entry inside this app. */
export function canGoBackInApp(): boolean {
    if (typeof window === "undefined") return false;
    const idx = (window.history.state as { idx?: number } | null)?.idx;
    return typeof idx === "number" && idx > 0;
}

type SubscribableRouter = {
    state: { location: Location };
    subscribe: (fn: (state: { location: Location }) => void) => () => void;
};

/** Call once in the browser, right after `createBrowserRouter`. */
export function trackRouterHistory(router: SubscribableRouter): () => void {
    const record = (location: Location) => {
        if (current?.key === location.key) return;
        if (current && current.pathname !== location.pathname) previous = current.pathname;
        current = { key: location.key, pathname: location.pathname };
    };
    record(router.state.location);
    return router.subscribe((state) => record(state.location));
}
