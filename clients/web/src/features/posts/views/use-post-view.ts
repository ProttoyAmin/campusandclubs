import React from "react";
import type { PostViewSource } from "@/realtime";
import { viewTracker } from "./view-tracker";

/**
 * Count a view of this post when its element is half on screen for a
 * second. Attach the returned ref to the card's root element.
 */
export function usePostView<T extends Element>(postId: string | undefined, source: PostViewSource) {
    const ref = React.useRef<T>(null);
    React.useEffect(() => {
        if (!postId || !ref.current) return;
        return viewTracker.watch(ref.current, postId, source);
    }, [postId, source]);
    return ref;
}

/** Count a view of an opened post right away (thread page). */
export function useOpenedPostView(postId: string | undefined, source: PostViewSource = "thread") {
    React.useEffect(() => {
        if (postId) viewTracker.seen(postId, source);
    }, [postId, source]);
}
