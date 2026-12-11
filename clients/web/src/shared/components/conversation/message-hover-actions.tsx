import { useState } from "react";
import { Button } from "design/components/ui/button";
import { Popover, PopoverContent, PopoverTrigger } from "design/components/ui/popover";
import { HugeiconsIcon } from "@hugeicons/react";
import { MoreVerticalIcon, ReplyIcon, SmileIcon } from "@hugeicons/core-free-icons";
import { cn } from "design/lib/utils";
import ResponsiveDropDownMenu from "../responsive-dropdown-menu";
import { DropdownMenuActions } from "../action-menu";
import { ReactionBar, ReactionMenuRow } from "./reaction-bar";
import type { MessageActionsModel } from "./types";

const iconButton = "rounded-full text-muted-foreground hover:text-foreground hover:bg-muted";

/**
 * Desktop hover toolbar: react, reply, more. Shows when the parent has
 * `group/message-row` and is hovered or focused. Hidden on small screens,
 * where the same actions come from long-pressing (MessageContextMenu).
 */
export function MessageHoverActions({
    actions,
    isOwn = false,
    hidden = false,
    className,
}: {
    actions: MessageActionsModel;
    isOwn?: boolean;
    /** e.g. while sending */
    hidden?: boolean;
    className?: string;
}) {
    const [menuOpen, setMenuOpen] = useState(false);
    const [reactOpen, setReactOpen] = useState(false);
    const pinned = menuOpen || reactOpen;

    if (hidden) return null;

    return (
        <div
            data-slot="message-hover-actions"
            className={cn(
                "hidden md:flex items-center gap-1 transition-opacity duration-150 shrink-0",
                pinned
                    ? "opacity-100 pointer-events-auto"
                    : "opacity-0 pointer-events-none group-hover/message-row:opacity-100 group-hover/message-row:pointer-events-auto group-focus-within/message-row:opacity-100 group-focus-within/message-row:pointer-events-auto",
                isOwn && "flex-row-reverse",
                className,
            )}
        >
            {actions.canReact && (
                <Popover open={reactOpen} onOpenChange={setReactOpen}>
                    <PopoverTrigger
                        render={
                            <Button size="icon-xs" variant="ghost" className={iconButton} aria-label="React">
                                <HugeiconsIcon icon={SmileIcon} className="size-4" />
                            </Button>
                        }
                    />
                    <PopoverContent side="top" className="w-auto p-1 rounded-full">
                        <ReactionBar
                            mine={actions.myReactions}
                            onReact={(emoji) => {
                                actions.onReact(emoji);
                                setReactOpen(false);
                            }}
                        />
                    </PopoverContent>
                </Popover>
            )}

            {actions.onReply && (
                <Button size="icon-xs" variant="ghost" className={iconButton} onClick={actions.onReply} aria-label="Reply">
                    <HugeiconsIcon icon={ReplyIcon} className="size-4" />
                </Button>
            )}

            <ResponsiveDropDownMenu
                open={menuOpen}
                onOpenChange={setMenuOpen}
                trigger={
                    <Button
                        variant="ghost"
                        size="icon-xs"
                        className={iconButton}
                        aria-label="More"
                        onClick={(e: React.MouseEvent) => e.stopPropagation()}
                    >
                        <HugeiconsIcon icon={MoreVerticalIcon} className="size-4" />
                    </Button>
                }
            >
                {actions.canReact && (
                    <ReactionMenuRow kind="dropdown" mine={actions.myReactions} onReact={actions.onReact} />
                )}
                <DropdownMenuActions sections={actions.sections} />
            </ResponsiveDropDownMenu>
        </div>
    );
}
