import PrivacySwitch from '@/features/user/components/profile-settings/privacy-switch';
import { usePrivacySettings } from '@/features/user/hooks/settings.hooks';
import { useUpdatePrivacyMutation } from '@/features/user/mutations/settings';
import NavigateButtons from '@/shared/components/navigate-buttons';
import { usePageHeader } from '@/shared/hooks/use-page-header';
import { Spinner } from 'design/components/ui/spinner';
import { toast } from 'design/components/ui/toast';
import React from 'react'

/** Private profile. PATCH me/privacy/ {is_private}. */
const AccountPrivacy = () => {
    const pageHeader = usePageHeader()
    const { data: privacy, isLoading } = usePrivacySettings();
    const update = useUpdatePrivacyMutation();
    const [isPrivate, setIsPrivate] = React.useState<boolean>(false);

    React.useEffect(() => {
        if (privacy) setIsPrivate(privacy.is_private);
    }, [privacy]);

    React.useEffect(() => {
        const id = pageHeader.push(
            <>
                <div className="flex items-center gap-4">
                    <NavigateButtons
                        hideForward
                    />
                    <h1 className="text-lg font-semibold">Private Profile</h1>
                </div>
            </>
        );

        return () => {
            pageHeader.pop(id)
        };
    }, [pageHeader.push, pageHeader.pop]);

    const onChange: React.Dispatch<React.SetStateAction<boolean>> = (value) => {
        const next = typeof value === "function" ? value(isPrivate) : value;
        setIsPrivate(next);
        update.mutate({ is_private: next }, {
            onSuccess: () => toast.add({
                type: "success",
                description: next ? "Your profile is private." : "Your profile is public.",
            }),
            onError: () => {
                setIsPrivate(!next);
                toast.add({ type: "error", description: "Couldn't update your profile privacy." });
            },
        });
    };

    if (isLoading) return <Spinner className="mx-auto" />;

    return (
        <div className='space-y-4'>
            <PrivacySwitch
                isPrivate={isPrivate}
                setIsPrivate={onChange}
            />
        </div>
    )
}

export default AccountPrivacy
