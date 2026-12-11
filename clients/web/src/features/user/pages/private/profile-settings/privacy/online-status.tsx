import NavigateButtons from '@/shared/components/navigate-buttons';
import { usePageHeader } from '@/shared/hooks/use-page-header';
import { RadioGroup, RadioGroupItem } from 'design/components/ui/radio-group';
import {
    Field,
    FieldContent,
    FieldDescription,
    FieldLabel,
} from "design/components/ui/field"
import { Spinner } from 'design/components/ui/spinner';
import { toast } from 'design/components/ui/toast';
import { usePrivacySettings } from '@/features/user/hooks/settings.hooks';
import { useUpdatePrivacyMutation } from '@/features/user/mutations/settings';
import React from 'react'

const options = [
    {
        value: "visible",
        label: "Show when I'm online",
        description: "People can see when you're online, away or busy.",
    },
    {
        value: "hidden",
        label: "Hide my online status",
        description: "Nobody sees your status. You still see your own.",
    },
] as const;

/** Online status. PATCH me/privacy/ {show_active_status}. */
const OnlineStatusPrivacy = () => {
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
                    <h1 className="text-lg font-semibold">Online Status</h1>
                </div>
            </>
        );

        return () => {
            pageHeader.pop(id)
        };
    }, [pageHeader.push, pageHeader.pop]);

    if (isLoading || !privacy) return <Spinner className="mx-auto" />;

    return (
        <RadioGroup
            value={privacy.show_active_status ? "visible" : "hidden"}
            className="w-fit"
            disabled={update.isPending}
            onValueChange={(value) =>
                update.mutate(
                    { show_active_status: value === "visible" },
                    { onError: () => toast.add({ type: "error", description: "Couldn't update your online status." }) },
                )
            }
        >
            {options.map((option) => (
                <Field orientation="horizontal" key={option.value}>
                    <RadioGroupItem value={option.value} id={`status-${option.value}`} />
                    <FieldContent>
                        <FieldLabel htmlFor={`status-${option.value}`}>{option.label}</FieldLabel>
                        <FieldDescription>{option.description}</FieldDescription>
                    </FieldContent>
                </Field>
            ))}
        </RadioGroup>
    )
}

export default OnlineStatusPrivacy
