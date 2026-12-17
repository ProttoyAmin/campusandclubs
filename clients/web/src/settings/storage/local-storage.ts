/**
 * Typed JSON over window.localStorage. Safe on the server (SSR) and when
 * storage is blocked or full: reads fall back, writes are skipped.
 *
 * `set`/`remove` fire a same-tab "local-storage" event with the key, so
 * `subscribe` hears changes from this tab as well as other tabs.
 */
const CHANGE_EVENT = "local-storage";

export class LocalStorageService {
    private get store(): globalThis.Storage | null {
        try {
            return typeof window !== "undefined" ? window.localStorage : null;
        } catch {
            return null;
        }
    }

    public get<T>(key: string, fallback: T): T {
        const raw = this.store?.getItem(key);
        if (raw == null) return fallback;
        try {
            return JSON.parse(raw) as T;
        } catch {
            return fallback;
        }
    }

    public set<T>(key: string, value: T): void {
        try {
            this.store?.setItem(key, JSON.stringify(value));
        } catch {
            return; // full or blocked
        }
        this.notify(key);
    }

    public remove(key: string): void {
        this.store?.removeItem(key);
        this.notify(key);
    }

    /** Run `listener` when `key` changes in this tab or another. Returns unsubscribe. */
    public subscribe(key: string, listener: () => void): () => void {
        if (typeof window === "undefined") return () => {};
        const onLocal = (e: Event) => {
            if ((e as CustomEvent<string>).detail === key) listener();
        };
        const onOther = (e: StorageEvent) => {
            if (e.key === key) listener();
        };
        window.addEventListener(CHANGE_EVENT, onLocal);
        window.addEventListener("storage", onOther);
        return () => {
            window.removeEventListener(CHANGE_EVENT, onLocal);
            window.removeEventListener("storage", onOther);
        };
    }

    private notify(key: string) {
        if (typeof window !== "undefined") {
            window.dispatchEvent(new CustomEvent(CHANGE_EVENT, { detail: key }));
        }
    }
}

export const local = new LocalStorageService();
