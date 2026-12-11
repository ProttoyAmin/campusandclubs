import { useEffect, useRef, useState } from "react";
import { Button } from "design/components/ui/button";
import { Spinner } from "design/components/ui/spinner";
import { Textarea } from "design/components/ui/textarea";
import { cn } from "design/lib/utils";

/**
 * Edit text in place (messages, comments, posts). Enter saves, Shift+Enter
 * adds a line, Escape cancels. `onSave` is only called when the text changed.
 */
export function InlineEditor({
    initialValue,
    onSave,
    onCancel,
    isPending = false,
    saveLabel = "Update",
    className,
}: {
    initialValue: string;
    onSave: (value: string) => void;
    onCancel: () => void;
    isPending?: boolean;
    saveLabel?: string;
    className?: string;
}) {
    const [value, setValue] = useState(initialValue);
    const ref = useRef<HTMLTextAreaElement>(null);

    useEffect(() => {
        const el = ref.current;
        if (!el) return;
        el.focus({ preventScroll: true });
        el.setSelectionRange(el.value.length, el.value.length);
    }, []);

    const save = () => {
        const next = value.trim();
        if (!next || next === initialValue) return onCancel();
        onSave(next);
    };

    return (
        <div
            className={cn("flex w-[min(28rem,80vw)] flex-col gap-2", className)}
            // keep long-press / right click on the editor from opening the row's context menu
            onContextMenu={(e) => e.stopPropagation()}
            onPointerDown={(e) => e.stopPropagation()}
        >
            <Textarea
                ref={ref}
                value={value}
                onChange={(e) => setValue(e.target.value)}
                onKeyDown={(e) => {
                    if (e.key === "Enter" && !e.shiftKey) {
                        e.preventDefault();
                        save();
                    } else if (e.key === "Escape") {
                        e.preventDefault();
                        onCancel();
                    }
                }}
                className="min-h-16 text-sm"
                aria-label="Edit"
            />
            <div className="flex justify-end gap-2">
                <Button size="sm" variant="ghost" onClick={onCancel} disabled={isPending}>
                    Cancel
                </Button>
                <Button size="sm" onClick={save} disabled={isPending || !value.trim()}>
                    {isPending ? <Spinner className="size-4" /> : saveLabel}
                </Button>
            </div>
        </div>
    );
}
