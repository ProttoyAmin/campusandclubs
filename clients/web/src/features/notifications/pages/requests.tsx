import { FollowRequestsTabs } from '@/features/connections'

/** Follow requests, read from the follow table (connections/requests/). */
const RequestsNotificationPage = () => {
    return (
        <div className="p-4">
            <FollowRequestsTabs />
        </div>
    )
}

export default RequestsNotificationPage
