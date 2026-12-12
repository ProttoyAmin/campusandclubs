import type { Notification } from "../../types";

/** A one-line quote of the post or comment the notice is about. */
export function TargetPreview({ notification }: { notification: Notification }) {
    const text = notification.target?.preview;
    if (!text) return null;
    return <p className="text-sm text-muted-foreground line-clamp-2 border-l-2 pl-2">{text}</p>;
}

export default TargetPreview;
