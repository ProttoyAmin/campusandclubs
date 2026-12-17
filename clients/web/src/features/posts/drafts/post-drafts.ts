/**
 * Post drafts, kept in this browser (localStorage, per user).
 *
 * Text, clubs and reply policy are saved; picked files are not (a File can't
 * be stored in localStorage). Swap the `drafts` store for a server one later
 * (drafts synced across devices, or scheduled posts) without touching callers.
 */
import React from "react";
import type { ReplyPolicy } from "../types";
import { storage } from "@/settings/storage";

export type PostDraft = {
    id: string;
    content: string;
    clubs: string[];
    reply_policy?: ReplyPolicy;
    savedAt: string;
};

const MAX_DRAFTS = 20;
const keyFor = (username: string) => `campus:post-drafts:${username}`;

const drafts = {
    read(username: string): PostDraft[] {
        if (!username) return [];
        const list = storage.local.get<PostDraft[]>(keyFor(username), []);
        return Array.isArray(list) ? list : [];
    },
    write(username: string, list: PostDraft[]) {
        if (username) storage.local.set(keyFor(username), list.slice(0, MAX_DRAFTS));
    },
};

const newId = () =>
    typeof crypto !== "undefined" && "randomUUID" in crypto
        ? crypto.randomUUID()
        : `${Date.now()}-${Math.random().toString(36).slice(2)}`;

/** The user's drafts, newest first, kept in sync across open dialogs and tabs. */
export function usePostDrafts(username?: string | null) {
    const user = username ?? "";
    const [list, setList] = React.useState<PostDraft[]>([]);

    React.useEffect(() => {
        const load = () => setList(drafts.read(user));
        load();
        return storage.local.subscribe(keyFor(user), load);
    }, [user]);

    /** Save (or update, when `id` is given). Returns the draft's id. */
    const save = React.useCallback(
        (draft: Omit<PostDraft, "id" | "savedAt"> & { id?: string | null }) => {
            const id = draft.id ?? newId();
            const rest = drafts.read(user).filter((item) => item.id !== id);
            drafts.write(user, [{ ...draft, id, savedAt: new Date().toISOString() }, ...rest]);
            return id;
        },
        [user],
    );

    const remove = React.useCallback(
        (id: string) => drafts.write(user, drafts.read(user).filter((item) => item.id !== id)),
        [user],
    );

    return { drafts: list, save, remove };
}
