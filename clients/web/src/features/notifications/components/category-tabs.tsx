import { NavLink } from "react-router-dom";
import { cn } from "design/lib/utils";
import { NOTIFICATION_CATEGORIES } from "../config/categories";
import { useNotificationCounts } from "../queries";

/** The notifications header tabs (All, Requests, Clubs, Likes, …). */
export function CategoryTabs() {
    const { data: counts } = useNotificationCounts();
    return (
        <nav className="flex gap-1 overflow-x-auto scrollbar-none">
            {NOTIFICATION_CATEGORIES.map((c) => {
                const badge = c.key === "requests" ? counts?.follow_requests ?? 0 : 0;
                return (
                    <NavLink
                        key={c.key}
                        to={c.path}
                        end
                        className={({ isActive }) =>
                            cn(
                                "flex shrink-0 items-center gap-1.5 rounded-full px-3 py-1.5 text-sm transition-colors",
                                isActive ? "bg-foreground text-background" : "text-muted-foreground hover:bg-muted",
                                !c.ready && "opacity-70",
                            )
                        }
                    >
                        {c.label}
                        {badge > 0 && <span className="rounded-full bg-blue-600 px-1.5 text-[10px] font-semibold text-white">{badge}</span>}
                    </NavLink>
                );
            })}
        </nav>
    );
}

export default CategoryTabs;
