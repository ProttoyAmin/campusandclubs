import { categoryByKey } from "../config/categories";
import { useNotifications } from "../queries";
import ComingSoon from "./coming-soon";
import NotificationList from "./notification-list";

/**
 * The body of a category tab. A built category filters by its verb
 * (one verb today; more verbs need a `verb__in` filter on the API);
 * a room that isn't built yet shows "coming soon".
 */
export function CategoryFeed({ categoryKey }: { categoryKey: string }) {
    const category = categoryByKey(categoryKey);
    const ready = !!category?.ready;
    const verb = category?.verbs?.length === 1 ? category.verbs[0] : undefined;
    const query = useNotifications(verb ? { verb } : {}, ready);
    if (!category) return null;
    if (!ready) return <ComingSoon label={category.label} />;
    return <NotificationList query={query} />;
}

export default CategoryFeed;
