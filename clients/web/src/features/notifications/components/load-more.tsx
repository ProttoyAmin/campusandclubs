import { useEffect, useRef } from "react";
import { Spinner } from "design/components/ui/spinner";

/** Calls `onVisible` when scrolled into view: infinite-scroll sentinel. */
export function LoadMore({ onVisible, loading, hasMore }: { onVisible: () => void; loading: boolean; hasMore: boolean }) {
    const ref = useRef<HTMLDivElement>(null);
    useEffect(() => {
        const el = ref.current;
        if (!el || !hasMore) return;
        const io = new IntersectionObserver(([entry]) => entry.isIntersecting && !loading && onVisible(), { rootMargin: "200px" });
        io.observe(el);
        return () => io.disconnect();
    }, [onVisible, loading, hasMore]);
    if (!hasMore) return null;
    return <div ref={ref} className="flex justify-center py-4">{loading && <Spinner />}</div>;
}

export default LoadMore;
