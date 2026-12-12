import { HugeiconsIcon } from "@hugeicons/react";
import { BellRingIcon } from "@hugeicons/core-free-icons";
import { useSession } from "@/features/auth/hooks";
import { useNotificationCounts } from "../queries";

/** Bell for the app nav, with the unseen badge. Live through socket counts. */
export function NotificationsNavIcon({ active = false }: { active?: boolean }) {
    const { data: session } = useSession();
    const signedIn = !!session?.data?.user?.id;
    const { data } = useNotificationCounts(signedIn);
    const count = signedIn ? data?.unseen ?? 0 : 0;

    return (
        <span className="relative inline-flex">
            {active
                ? <HugeiconsIcon icon={BellRingIcon} size={20} color="currentColor" stroke="currentColor" fill="currentColor" />
                : <HugeiconsIcon icon={BellRingIcon} size={20} />}
            {count > 0 && (
                <span
                    aria-label={`${count} new notifications`}
                    className="absolute -top-1.5 -right-2 flex h-4 min-w-4 items-center justify-center rounded-full bg-blue-600 px-1 text-[10px] font-semibold leading-none text-white ring-2 ring-background"
                >
                    {count > 99 ? "99+" : count}
                </span>
            )}
        </span>
    );
}

export default NotificationsNavIcon;
