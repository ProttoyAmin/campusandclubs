/**
 * Post view tracking: an observer + batcher on the shared socket.
 *
 *   PostCard ──watch(el, id, source)──▶ ViewTracker ──post:view {items}──▶ socket
 *
 * - One IntersectionObserver for every card on the page. A post counts as
 *   seen once at least half of it stays on screen for a second
 *   (`seen(id)` records an opened post right away, e.g. the thread page).
 * - Seen ids collect in a batch that is sent every 10 s, when 25 are waiting,
 *   and when the tab hides (so a closed tab doesn't lose them).
 * - Each post is sent at most once per page view per source; the server adds
 *   its own 10-minute cooldown per viewer and post (apps/posts/services/view_service.py).
 * - Nothing is sent while logged out: socket.send drops events when no
 *   connection is wanted.
 *
 * Other "seen" signals can use the same pattern later: subscribe through
 * `watch`, add a ClientEvent, send through `socket`.
 */
import { ClientEvent, socket, type PostViewItem, type PostViewSource } from "@/realtime";

const VISIBLE_RATIO = 0.5;
const DWELL_MS = 1000;
const FLUSH_MS = 10_000;
const MAX_BATCH = 25;

type Watched = { id: string; source: PostViewSource; timer: ReturnType<typeof setTimeout> | null };

class ViewTracker {
    private observer: IntersectionObserver | null = null;
    private watched = new Map<Element, Watched>();
    private sent = new Set<string>();
    private batch: PostViewItem[] = [];

    private get ready() {
        return typeof window !== "undefined" && "IntersectionObserver" in window;
    }

    private start() {
        if (this.observer || !this.ready) return;
        this.observer = new IntersectionObserver((entries) => this.onIntersect(entries), {
            threshold: [0, VISIBLE_RATIO],
        });
        setInterval(() => this.flush(), FLUSH_MS);
        document.addEventListener("visibilitychange", this.onVisibility);
        window.addEventListener("pagehide", this.onHide);
    }

    private onVisibility = () => {
        if (document.visibilityState === "hidden") this.flush();
    };

    private onHide = () => this.flush();

    private onIntersect(entries: IntersectionObserverEntry[]) {
        for (const entry of entries) {
            const item = this.watched.get(entry.target);
            if (!item) continue;
            const visible = entry.isIntersecting && entry.intersectionRatio >= VISIBLE_RATIO;
            if (visible && !item.timer) {
                item.timer = setTimeout(() => {
                    item.timer = null;
                    this.seen(item.id, item.source);
                }, DWELL_MS);
            } else if (!visible && item.timer) {
                clearTimeout(item.timer);
                item.timer = null;
            }
        }
    }

    /** Watch a card's element. Returns the function that stops watching. */
    watch(el: Element, id: string, source: PostViewSource): () => void {
        this.start();
        if (!this.observer) return () => {};
        this.watched.set(el, { id, source, timer: null });
        this.observer.observe(el);
        return () => {
            const item = this.watched.get(el);
            if (item?.timer) clearTimeout(item.timer);
            this.watched.delete(el);
            this.observer?.unobserve(el);
        };
    }

    /** Record a view now (an opened post). */
    seen(id: string, source: PostViewSource) {
        const key = `${source}:${id}`;
        if (this.sent.has(key)) return;
        this.sent.add(key);
        this.batch.push({ id, source });
        if (this.batch.length >= MAX_BATCH) this.flush();
    }

    /** Send what is waiting. */
    flush() {
        if (!this.batch.length) return;
        const items = this.batch;
        this.batch = [];
        socket.send(ClientEvent.PostView, { items });
    }
}

const g = globalThis as typeof globalThis & { __postViewTracker?: ViewTracker };
/** One tracker per tab (kept across hot reloads). */
export const viewTracker: ViewTracker = g.__postViewTracker ?? (g.__postViewTracker = new ViewTracker());
