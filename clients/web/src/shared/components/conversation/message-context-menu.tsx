import type { ReactNode } from "react";
import { ContextMenu, ContextMenuContent, ContextMenuTrigger } from "design/components/ui/context-menu";
import { cn } from "design/lib/utils";
import { ContextMenuActions } from "../action-menu";
import { ReactionMenuRow } from "./reaction-bar";
import type { MessageActionsModel } from "./types";

/**
 * Wraps a whole message line (w-full), so long-pressing anywhere on it opens
 * the actions on touch screens (right click does the same on desktop).
 */
export function MessageContextMenu({
    actions,
    children,
    className,
}: {
    actions: MessageActionsModel;
    children: ReactNode;
    className?: string;
}) {
    return (
        <ContextMenu>
            <ContextMenuTrigger className={cn("block w-full", className)}>{children}</ContextMenuTrigger>
            <ContextMenuContent className="bg-background min-w-56">
                {actions.canReact && (
                    <ReactionMenuRow kind="context" mine={actions.myReactions} onReact={actions.onReact} />
                )}
                <ContextMenuActions sections={actions.sections} />
            </ContextMenuContent>
        </ContextMenu>
    );
}
