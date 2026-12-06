import React from "react";
import { useBeforeUnload, useBlocker } from "react-router-dom";
import { useShakeDocument } from "@/shared/hooks/use-screen-shake";

type Options = {
    /** While true, leaving is blocked and a reload/close asks for confirmation. */
    isDirty: boolean;
    /** Paths that count as "still here" (e.g. a role's own tabs). Default: same pathname. */
    isInside?: (pathname: string) => boolean;
};

/**
 * Guards a form with unsaved changes, the same way the role editor does:
 * in-app navigation is blocked (and the page shakes), and closing or
 * reloading the tab asks the browser to confirm.
 *
 * Pair it with <AppSnackbar open={isDirty}> and use `isBlocked` to change
 * the snackbar text while a navigation is waiting.
 */
export function useUnsavedChanges({ isDirty, isInside }: Options) {
    const shake = useShakeDocument();
    // Set right before a navigation the page starts itself (e.g. after discarding).
    const allowLeaveRef = React.useRef(false);

    const blocker = useBlocker(({ currentLocation, nextLocation }) => {
        if (allowLeaveRef.current || !isDirty) return false;
        const inside = isInside
            ? isInside(nextLocation.pathname)
            : nextLocation.pathname === currentLocation.pathname;
        return !inside;
    });

    const blockerRef = React.useRef(blocker);
    blockerRef.current = blocker;

    const blockedKey = blocker.state === "blocked" ? blocker.location.key : null;
    React.useEffect(() => {
        if (blockedKey) shake();
    }, [blockedKey, shake]);

    useBeforeUnload(
        React.useCallback(
            (event: BeforeUnloadEvent) => {
                if (!isDirty) return;
                event.preventDefault();
                event.returnValue = "";
            },
            [isDirty],
        ),
    );

    return {
        isBlocked: blocker.state === "blocked",
        /** Let the waiting navigation (if any) through, e.g. after save or discard. */
        proceed: React.useCallback(() => {
            const current = blockerRef.current;
            if (current.state === "blocked") current.proceed();
        }, []),
        /** Stay on the page and drop the waiting navigation. */
        stay: React.useCallback(() => {
            const current = blockerRef.current;
            if (current.state === "blocked") current.reset();
        }, []),
        /** Call right before navigating away yourself, so the guard lets it pass. */
        allowLeave: React.useCallback(() => {
            allowLeaveRef.current = true;
        }, []),
        /** Re-arm the guard (e.g. when the edited record changes). */
        rearm: React.useCallback(() => {
            allowLeaveRef.current = false;
        }, []),
    };
}
