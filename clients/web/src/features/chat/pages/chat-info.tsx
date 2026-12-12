import React from 'react'
import { useDMOutlet } from '../context/use-chat-outlet';
import { usePageHeader } from '@/shared/hooks/use-page-header';
import NavigateButtons from '@/shared/components/navigate-buttons';

const ChatInfo = () => {
    const { chat, isLoading, chatError } = useDMOutlet();
    const pageHeader = usePageHeader();

    React.useEffect(() => {
        const id = pageHeader.push(
            <>
                <NavigateButtons hideForward />
                header
            </>
        )
        return () => pageHeader.pop(id)
    }, [pageHeader.push, pageHeader.pop])

    if (isLoading) {
        return (
            <>Loading...</>
        )
    }

    return (
        <div>ChatInfo</div>
    )
}

export default ChatInfo