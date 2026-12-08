/**
 * The unsaved-changes snackbar used by every club settings page (same text
 * and buttons as Privacy & access), plus a tiny draft-state hook so each
 * page stays plain HTML until the real UI is built.
 */
import React from "react";
import { Button } from "design/components/ui/button";
import AppSnackbar from "@/shared/components/app-snackbar";
import { useUnsavedChanges } from "@/shared/hooks/use-unsaved-changes";

/** Editable copy of `saved`; `isDirty` compares field by field. */
export function useDraft<T extends Record<string, unknown>>(saved: T | undefined) {
    const [draft, setDraft] = React.useState<Partial<T>>({});

    // Drop edits that now match what the server has (e.g. after a refetch).
    React.useEffect(() => {
        setDraft({});
    }, [saved]);

    const values = React.useMemo(() => ({ ...(saved ?? {}), ...draft }) as T, [saved, draft]);
    const changes = React.useMemo(() => {
        const out: Partial<T> = {};
        for (const key of Object.keys(draft) as (keyof T)[]) {
            if (!saved || draft[key] !== saved[key]) out[key] = draft[key];
        }
        return out;
    }, [draft, saved]);
    const isDirty = Object.keys(changes).length > 0;

    const set = <K extends keyof T>(key: K, value: T[K]) =>
        setDraft((prev) => ({ ...prev, [key]: value }));

    return { values, changes, isDirty, set, discard: () => setDraft({}) };
}

/** First error message from the API error envelope. */
export function apiErrorMessage(error: unknown, fallback = "Couldn't save. Please try again."): string {
    const data = (error as { response?: { data?: { errors?: { message?: string }[]; detail?: string } } })
        ?.response?.data;
    return data?.errors?.[0]?.message ?? data?.detail ?? fallback;
}

type SettingsSaveBarProps = {
    isDirty: boolean;
    isPending: boolean;
    /** What is being edited, e.g. "preferences". */
    label: string;
    error?: string | null;
    onSave: () => void;
    onDiscard: () => void;
    guard: ReturnType<typeof useUnsavedChanges>;
};

const SettingsSaveBar = ({ isDirty, isPending, label, error, onSave, onDiscard, guard }: SettingsSaveBarProps) => (
    <AppSnackbar open={isDirty}>
        <div className="min-w-0">
            <p className="text-sm font-semibold">
                {guard.isBlocked ? "You’re leaving with unsaved changes." : `You have unsaved changes to ${label}.`}
            </p>
            <p className="text-sm text-muted-foreground">
                {error ?? "Save your changes or discard them before leaving."}
            </p>
        </div>
        <div className="flex shrink-0 items-center justify-end gap-2">
            <Button type="button" variant="ghost" disabled={isPending} onClick={onDiscard}>
                Discard
            </Button>
            <Button type="button" disabled={isPending} onClick={onSave}>
                {isPending ? "Saving…" : "Save changes"}
            </Button>
        </div>
    </AppSnackbar>
);

export default SettingsSaveBar;
