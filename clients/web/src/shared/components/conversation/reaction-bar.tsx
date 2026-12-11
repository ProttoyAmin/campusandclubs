import { cn } from "design/lib/utils";
import { ContextMenuItem } from "design/components/ui/context-menu";
import { DropdownMenuItem } from "design/components/ui/dropdown-menu";
import { QUICK_REACTIONS } from "./utils";

type Props = {
    /** emojis I've already reacted with; clicking one again removes it */
    mine: string[];
    /** toggles that emoji */
    onReact: (emoji: string) => void;
    /** defaults to QUICK_REACTIONS */
    emojis?: readonly string[];
    className?: string;
};

const emojiClass = (active: boolean) =>
    cn(
        "flex size-9 items-center justify-center rounded-full text-xl transition-transform hover:scale-110 hover:bg-muted cursor-pointer",
        active && "bg-primary/15 ring-1 ring-primary/40",
    );

/** Quick reactions as plain buttons (for a popover). */
export function ReactionBar({ mine, onReact, emojis = QUICK_REACTIONS, className }: Props) {
    return (
        <div className={cn("flex items-center gap-0.5", className)} role="group" aria-label="React">
            {emojis.map((emoji) => (
                <button
                    key={emoji}
                    type="button"
                    className={emojiClass(mine.includes(emoji))}
                    onClick={() => onReact(emoji)}
                    aria-pressed={mine.includes(emoji)}
                >
                    {emoji}
                </button>
            ))}
        </div>
    );
}

/** The same row as menu items, so picking one closes the menu. */
export function ReactionMenuRow({ mine, onReact, emojis = QUICK_REACTIONS, kind }: Props & { kind: "context" | "dropdown" }) {
    const Item = kind === "context" ? ContextMenuItem : DropdownMenuItem;
    return (
        <div className="flex items-center justify-between gap-0.5 px-1 py-1" role="group" aria-label="React">
            {emojis.map((emoji) => (
                <Item
                    key={emoji}
                    className={cn(emojiClass(mine.includes(emoji)), "p-0 justify-center")}
                    onClick={() => onReact(emoji)}
                >
                    {emoji}
                </Item>
            ))}
        </div>
    );
}
