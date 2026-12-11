import { cn } from "design/lib/utils";
import type { ReactionSummary } from "./types";

type Props = {
    reactions: ReactionSummary[] | undefined;
    myId?: string;
    /** toggles that emoji for me */
    onReact: (emoji: string) => void;
    align?: "start" | "end";
    className?: string;
};

/** Reaction chips under a message/post. Clicking one toggles that emoji for me. */
export function ReactionChips({ reactions, myId, onReact, align = "start", className }: Props) {
    if (!reactions?.length) return null;
    return (
        <div className={cn("flex flex-wrap gap-1 -mt-1", align === "end" ? "justify-end" : "justify-start", className)}>
            {reactions.map((r) => {
                const mine = r.users.some((u) => u.id === myId);
                return (
                    <button
                        key={r.emoji}
                        type="button"
                        title={r.users.map((u) => u.username).join(", ")}
                        onClick={() => onReact(r.emoji)}
                        aria-pressed={mine}
                        className={cn(
                            "flex items-center gap-1 rounded-full border bg-background px-1.5 py-0.5 text-xs shadow-xs cursor-pointer hover:bg-muted",
                            mine && "border-primary/50 bg-primary/10",
                        )}
                    >
                        <span className="text-sm leading-none">{r.emoji}</span>
                        {r.count > 1 && <span className="text-muted-foreground">{r.count}</span>}
                    </button>
                );
            })}
        </div>
    );
}
