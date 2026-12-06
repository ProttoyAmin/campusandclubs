import { HugeiconsIcon } from "@hugeicons/react";
import { ViewOffSlashIcon } from "@hugeicons/core-free-icons";
import EmptyState from "@/shared/components/empty-state";

export function RestrictedAccess({
    description = "You don't have permission to view this page.",
}: {
    description?: string;
}) {
    return (
        <div className="w-full h-full flex flex-col justify-center items-center">
            <EmptyState
                title="Restricted Access"
                description={description}
                icon={<HugeiconsIcon icon={ViewOffSlashIcon} />}
            />
        </div>
    );
}
