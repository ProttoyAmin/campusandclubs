import { type Notification } from '../http/notifications.http';
import { getTimeAgo } from '@/utils/format-date';

/**
 * Club notices (club_* verbs): application results, interview stage, kicks,
 * bans, timeouts and removed posts. The backend writes the full sentence in
 * `description`, so this only shows it with the time. Plain for now.
 */
const ClubVerb = ({ notification }: { notification: Notification }) => {
    return (
        <div className='w-full flex flex-col gap-1 hover:bg-muted p-3 rounded-lg'>
            <span>{notification.description}</span>
            <small className='text-xs text-muted-foreground'>{getTimeAgo(notification.created_at)}</small>
        </div>
    )
}

export default ClubVerb
