/**
 * The bar that slides up while members are ticked in the table: how many,
 * Email, Ban, and More (Timeout, Kick). Each action shows only with its
 * own permission ("Send emails" alone shows only Email). It only reports
 * clicks; the page opens the dialogs.
 */
import { HugeiconsIcon } from "@hugeicons/react";
import { BanIcon, ClockPlusIcon, Mail01Icon, MoreVerticalIcon, WorkoutKickingIcon } from "@hugeicons/core-free-icons";
import { Button } from "design/components/ui/button";
import {
    DropdownMenu,
    DropdownMenuContent,
    DropdownMenuGroup,
    DropdownMenuItem,
    DropdownMenuTrigger,
} from "design/components/ui/dropdown-menu";
import AppSnackbar from "@/shared/components/app-snackbar";
import { useClubAccess } from "@/features/club/access";
import type { BulkAction } from "@/features/club/hooks/use-bulk-moderation";

export type SelectionAction = BulkAction | "email";

type MembersSelectionSnackbarProps = {
    count: number;
    /** Selected members the actions can't apply to (you, the owner). */
    skipped?: number;
    onAction: (action: SelectionAction) => void;
    onClear: () => void;
    busy?: boolean;
};

export function MembersSelectionSnackbar({ count, skipped = 0, onAction, onClear, busy }: MembersSelectionSnackbarProps) {
    const { can } = useClubAccess();
    const canKick = can("members.kick");
    const canBan = can("members.ban");
    const canEmail = can("emails.send");

    return (
        <AppSnackbar open={count > 0}>
            <div className="text-sm">
                <span className="font-medium">{count} selected</span>
                {skipped > 0 && (canKick || canBan) && (
                    <span className="text-muted-foreground"> ({skipped} skipped for moderation)</span>
                )}
            </div>
            <div className="flex items-center gap-2">
                <Button variant="ghost" size="sm" onClick={onClear} disabled={busy}>
                    Clear
                </Button>
                {canEmail && (
                    <Button variant="outline" size="sm" onClick={() => onAction("email")} disabled={busy}>
                        <HugeiconsIcon icon={Mail01Icon} />
                        Email
                    </Button>
                )}
                {canBan && (
                    <Button variant="destructive" size="sm" onClick={() => onAction("ban")} disabled={busy}>
                        <HugeiconsIcon icon={BanIcon} />
                        Ban
                    </Button>
                )}
                {canKick && (
                    <DropdownMenu>
                        <DropdownMenuTrigger render={<Button variant="outline" size="sm" disabled={busy} />}>
                            <HugeiconsIcon icon={MoreVerticalIcon} />
                            More
                        </DropdownMenuTrigger>
                        <DropdownMenuContent align="end" className="w-44">
                            <DropdownMenuGroup>
                                <DropdownMenuItem onClick={() => onAction("timeout")}>
                                    <HugeiconsIcon icon={ClockPlusIcon} />
                                    Timeout
                                </DropdownMenuItem>
                                <DropdownMenuItem variant="destructive" onClick={() => onAction("kick")}>
                                    <HugeiconsIcon icon={WorkoutKickingIcon} />
                                    Kick
                                </DropdownMenuItem>
                            </DropdownMenuGroup>
                        </DropdownMenuContent>
                    </DropdownMenu>
                )}
            </div>
        </AppSnackbar>
    );
}

export default MembersSelectionSnackbar;
