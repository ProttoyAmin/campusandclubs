import { HugeiconsIcon } from "@hugeicons/react";
import { MessageCircleIcon } from "@hugeicons/core-free-icons";
import { useSession } from "@/features/auth/hooks";
import { useUnreadTotals } from "../queries";

/**
 * Chats icon for the app nav with an unread badge (number of chats with
 * unread messages). Kept live by the socket handlers, which refresh
 * ["chats", "unread"] on new messages and seen events.
 */
const ChatsNavIcon = ({ active = false }: { active?: boolean }) => {
    const { data: session } = useSession();
    const signedIn = !!session?.data?.user?.id;
    const { data } = useUnreadTotals(signedIn);
    const count = signedIn ? (data?.chats ?? 0) : 0;

    return (
        <span className="relative inline-flex">
            {active ? (
                <HugeiconsIcon
                    icon={MessageCircleIcon}
                    size={20}
                    color="currentColor"
                    strokeWidth={2}
                    stroke="currentColor"
                    fill="currentColor"
                />
            ) : (
                <HugeiconsIcon icon={MessageCircleIcon} size={20} />
            )}
            {count > 0 && (
                <span
                    aria-label={`${count} unread chats`}
                    className="absolute -top-1.5 -right-2 min-w-4 h-4 px-1 rounded-full bg-blue-600 text-[10px] font-semibold leading-none text-white flex items-center justify-center ring-2 ring-background"
                >
                    {count > 99 ? "99+" : count}
                </span>
            )}
        </span>
    );
};

export default ChatsNavIcon;
