
import {
    AlertTriangle,
    Ban,
    Clock,
} from "lucide-react";

import { GlassPanel } from "design/components/glassyui/glass-panel";
import { getMediumDateShortTime } from "@/utils/format-date";
import type { MySanctionStatus } from "../../types/admin";


interface SanctionsBannerProps {
    sanctions: MySanctionStatus;
}

export function SanctionsBanner({ sanctions }: SanctionsBannerProps) {
    const {
        is_banned,
        ban_reason,
        is_timed_out,
        timeout_until,
        timeout_reason,
    } = sanctions;

    if (!is_banned && !is_timed_out) return null;

    return (
        <GlassPanel variant="card" elevation="raised" lens={is_timed_out} className="p-0">
            <div className="space-y-2 px-4 py-3">
                {is_banned && (
                    <div className="flex items-center gap-3">
                        <Ban className="size-4 shrink-0 text-destructive" />

                        <p className="min-w-0 flex-1 text-sm">
                            <span className="font-semibold text-destructive">
                                Account banned
                            </span>
                            <span className="text-muted-foreground">
                                {" — "}
                                {ban_reason || "No reason was provided."}
                            </span>
                        </p>
                    </div>
                )}

                {is_timed_out && (
                    <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
                        <Clock className="size-4 shrink-0 text-amber-500" />

                        <p className="min-w-0 flex-1 text-xs">
                            <span className="font-semibold text-amber-600 dark:text-amber-400">
                                Temporary timeout
                            </span>
                            <span className="text-muted-foreground">
                                {" — "}
                                {timeout_reason || "No reason was provided."}
                            </span>
                        </p>

                        {timeout_until && (
                            <span className="flex shrink-0 items-center gap-1 text-xs text-muted-foreground">
                                <AlertTriangle className="size-3" />
                                Until {getMediumDateShortTime(timeout_until)}
                            </span>
                        )}
                    </div>
                )}
            </div>
        </GlassPanel>
    );
}
