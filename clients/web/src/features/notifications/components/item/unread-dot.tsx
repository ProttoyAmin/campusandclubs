/** The blue dot on an unread notice. */
export function UnreadDot({ unread }: { unread: boolean }) {
    if (!unread) return null;
    return <span aria-label="Unread" className="mt-2 size-2 shrink-0 rounded-full bg-blue-600" />;
}

export default UnreadDot;
