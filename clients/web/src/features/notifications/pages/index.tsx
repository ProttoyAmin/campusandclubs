import NotificationList from "../components/notification-list";
import { useMarkSeenOnOpen } from "../hooks/use-mark-seen-on-open";
import { useNotifications } from "../queries";

/** All notifications. Opening it clears the bell badge. */
const NotificationsPage = () => {
    useMarkSeenOnOpen();
    const query = useNotifications();
    return <NotificationList query={query} />;
};

export default NotificationsPage;
