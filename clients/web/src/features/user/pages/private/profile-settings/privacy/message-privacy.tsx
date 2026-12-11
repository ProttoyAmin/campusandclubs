import NavigateButtons from '@/shared/components/navigate-buttons';
import { usePageHeader } from '@/shared/hooks/use-page-header';
import { RadioGroup, RadioGroupItem } from 'design/components/ui/radio-group';
import {
    Field,
    FieldContent,
    FieldDescription,
    FieldLabel,
} from "design/components/ui/field"
import { Separator } from 'design/components/ui/separator';
import { Spinner } from 'design/components/ui/spinner';
import { toast } from 'design/components/ui/toast';
import React from 'react';
import type { MessageRequestChoiceEnum } from '@campus/api';
import ReadReceiptsSwitch from '@/features/chat/components/read-receipts-switch';
import { usePrivacySettings } from '@/features/user/hooks/settings.hooks';
import { useUpdatePrivacyMutation } from '@/features/user/mutations/settings';

interface MessagePrivacyOption {
    value: MessageRequestChoiceEnum;
    label: string;
    description: string;
}

const options: MessagePrivacyOption[] = [
    {
        value: "everyone",
        label: "Everyone",
        description: "Anyone can message you. People you don't follow back land in message requests.",
    },
    {
        value: "followers",
        label: "Followers",
        description: "Only people who follow you can start a conversation.",
    },
    {
        value: "mutual",
        label: "Mutual",
        description: "Only people you follow back can message you.",
    },
    {
        value: "none",
        label: "No one",
        description: "No one can start a new conversation with you.",
    },
];

/** Who may message me, and read receipts. PATCH me/privacy/. */
const MessagePrivacy = () => {
    const pageHeader = usePageHeader();
    const { data: privacy, isLoading } = usePrivacySettings();
    const update = useUpdatePrivacyMutation();

    React.useEffect(() => {
        const id = pageHeader.push(
            <>
                <div className="flex items-center gap-4">
                    <NavigateButtons
                        hideForward
                    />
                    <h1 className="text-lg font-semibold">Messages</h1>
                </div>
            </>
        );

        return () => {
            pageHeader.pop(id)
        };
    }, [pageHeader.push, pageHeader.pop]);

    if (isLoading || !privacy) return <Spinner className="mx-auto" />;

    return (
        <div className='space-y-6'>
            <section className="space-y-3">
                <h2 className="font-semibold text-md">Who can message you</h2>
                <RadioGroup
                    value={privacy.message_request_choice}
                    className="w-fit"
                    disabled={update.isPending}
                    onValueChange={(value) =>
                        update.mutate(
                            { message_request_choice: value as MessageRequestChoiceEnum },
                            { onError: () => toast.add({ type: "error", description: "Couldn't update who can message you." }) },
                        )
                    }
                >
                    {options.map((option) => (
                        <Field orientation="horizontal" key={option.value}>
                            <RadioGroupItem value={option.value} id={`messages-${option.value}`} />
                            <FieldContent>
                                <FieldLabel htmlFor={`messages-${option.value}`}>{option.label}</FieldLabel>
                                <FieldDescription>
                                    {option.description}
                                </FieldDescription>
                            </FieldContent>
                        </Field>
                    ))}
                </RadioGroup>
            </section>
            <Separator />
            <ReadReceiptsSwitch initial={privacy.read_receipts} />
        </div>
    )
}

export default MessagePrivacy
