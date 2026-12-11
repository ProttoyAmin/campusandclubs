import React from "react";
import { XIcon } from "lucide-react";
import { Badge } from "design/components/ui/badge";
import { cn } from "design/lib/utils";

type EmailListInputProps = {
    id?: string;
    value: string[];
    onChange: (value: string[]) => void;
    onBlur?: () => void;
    placeholder?: string;
    disabled?: boolean;
    invalid?: boolean;
    /** Indexes of entries the schema rejected, to mark their chips. */
    invalidIndexes?: number[];
    className?: string;
};

const SEPARATORS = /[\s,;]+/;

/**
 * A list of email addresses as chips. Typing a comma, space, semicolon or
 * Enter (or pasting a list, or leaving the field) turns the text into chips;
 * Backspace in the empty box removes the last one. Validation is the form's
 * job: bad addresses are kept and marked through `invalidIndexes`.
 */
export function EmailListInput({
    id,
    value,
    onChange,
    onBlur,
    placeholder,
    disabled,
    invalid,
    invalidIndexes = [],
    className,
}: EmailListInputProps) {
    const [draft, setDraft] = React.useState("");

    const commit = (text: string) => {
        const parts = text.split(SEPARATORS).map((p) => p.trim().toLowerCase()).filter(Boolean);
        if (parts.length === 0) return;
        const next = [...value];
        for (const part of parts) if (!next.includes(part)) next.push(part);
        onChange(next);
        setDraft("");
    };

    const removeAt = (index: number) => onChange(value.filter((_, i) => i !== index));

    return (
        <div
            className={cn(
                "flex min-h-9 w-full flex-wrap items-center gap-1 rounded-md border px-2 py-1 text-sm",
                invalid && "border-destructive",
                disabled && "opacity-50",
                className,
            )}
            aria-invalid={invalid}
        >
            {value.map((address, index) => (
                <Badge
                    key={address}
                    variant={invalidIndexes.includes(index) ? "destructive" : "secondary"}
                    className="gap-1"
                >
                    {address}
                    {!disabled && (
                        <button type="button" onClick={() => removeAt(index)} aria-label={`Remove ${address}`}>
                            <XIcon className="size-3" />
                        </button>
                    )}
                </Badge>
            ))}
            <input
                id={id}
                type="email"
                multiple
                value={draft}
                disabled={disabled}
                placeholder={value.length === 0 ? placeholder : undefined}
                className="min-w-32 flex-1 bg-transparent outline-none"
                onChange={(e) => {
                    const text = e.target.value;
                    if (SEPARATORS.test(text)) commit(text);
                    else setDraft(text);
                }}
                onKeyDown={(e) => {
                    if (e.key === "Enter") {
                        e.preventDefault();
                        commit(draft);
                    } else if (e.key === "Backspace" && draft === "" && value.length > 0) {
                        removeAt(value.length - 1);
                    }
                }}
                onPaste={(e) => {
                    e.preventDefault();
                    commit(draft + e.clipboardData.getData("text"));
                }}
                onBlur={() => {
                    commit(draft);
                    onBlur?.();
                }}
            />
        </div>
    );
}

export default EmailListInput;
