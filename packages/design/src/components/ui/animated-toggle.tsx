
import { useState } from "react";
import { cn } from "./../../lib/utils";

interface AnimatedToggleProps {
    checked?: boolean;
    defaultChecked?: boolean;
    onCheckedChange?: (checked: boolean) => void;
    disabled?: boolean;
    className?: string;
}

export function AnimatedToggle({
    checked,
    defaultChecked = false,
    onCheckedChange,
    disabled,
    className,
}: AnimatedToggleProps) {
    const [internalChecked, setInternalChecked] = useState(defaultChecked);
    const [init, setInit] = useState(false);

    const controlled = checked !== undefined;
    const on = controlled ? checked : internalChecked;

    function handleToggle() {
        if (disabled) return;

        const next = !on;

        setInit(true);

        if (!controlled) {
            setInternalChecked(next);
        }

        onCheckedChange?.(next);
    }

    return (
        <button
            type="button"
            role="switch"
            aria-checked={on}
            disabled={disabled}
            data-on={on ? "true" : "false"}
            className={cn(
                "t-toggle",
                init && "is-init",
                disabled && "cursor-not-allowed opacity-50",
                className
            )}
            onClick={handleToggle}
        >
            <span className="t-toggle-thumb" aria-hidden="true" />
        </button>
    );
}
