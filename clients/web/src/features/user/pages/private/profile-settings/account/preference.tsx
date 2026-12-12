import React from "react";
import type { DefaultPostVisibilityEnum } from "@campus/api";
import NavigateButtons from "@/shared/components/navigate-buttons";
import { usePageHeader } from "@/shared/hooks/use-page-header";
import { RadioGroup, RadioGroupItem } from "design/components/ui/radio-group";
import {
    Field,
    FieldContent,
    FieldDescription,
    FieldLabel,
} from "design/components/ui/field";
import { Separator } from "design/components/ui/separator";
import { Spinner } from "design/components/ui/spinner";
import { Switch } from "design/components/ui/switch";
import { toast } from "design/components/ui/toast";
import { usePreferences } from "@/features/user/hooks/settings.hooks";
import { useUpdatePreferencesMutation } from "@/features/user/mutations/settings";

const visibilityOptions: {
    value: DefaultPostVisibilityEnum;
    label: string;
    description: string;
}[] = [
        {
            value: "public",
            label: "Everyone",
            description: "Anyone who can see your profile.",
        },
        {
            value: "followers",
            label: "Followers",
            description: "Only people who follow you.",
        },
        {
            value: "private",
            label: "Only me",
            description: "Nobody else sees the post.",
        },
    ];

/** Preferences. GET/PATCH me/preference/ (show_in_search, default_post_visibility). */
const PreferencePage = () => {
    const pageHeader = usePageHeader();
    const { data: prefs, isLoading } = usePreferences();
    const update = useUpdatePreferencesMutation({
        onSuccess: () =>
            toast.add({
                type: "success",
                title: "Saved",
                description: "Your preferences have been saved.",
            }),
        onError: () =>
            toast.add({
                type: "error",
                description: "Couldn't save your preferences.",
            }),
    });

    React.useEffect(() => {
        const id = pageHeader.push(
            <div className="flex items-center gap-4">
                <NavigateButtons hideForward />
                <h1 className="text-lg font-semibold">Preferences</h1>
            </div>,
        );
        return () => {
            pageHeader.pop(id);
        };
    }, [pageHeader.push, pageHeader.pop]);

    if (isLoading || !prefs) return <Spinner className="mx-auto" />;

    return (
        <div className="space-y-6">
            <Field orientation="horizontal">
                <FieldContent className="w-full">
                    <FieldLabel
                        htmlFor="pref-show-in-search"
                        className="font-semibold text-md"
                    >
                        Show me in search
                    </FieldLabel>
                    <FieldDescription className="text-sm">
                        When this is off, people can't find you in search or user lists.
                        Anyone with your profile link can still open it.
                    </FieldDescription>
                </FieldContent>
                <Switch
                    id="pref-show-in-search"
                    checked={prefs.show_in_search ?? true}
                    disabled={update.isPending}
                    onCheckedChange={(checked) =>
                        update.mutate({ show_in_search: checked })
                    }
                />
            </Field>
            <Separator />
            <section className="space-y-3">
                <div>
                    <h2 className="font-semibold text-md">Who sees new posts</h2>
                    <p className="text-sm text-muted-foreground">
                        The audience a new post starts with. You can change it on each post.
                    </p>
                </div>
                <RadioGroup
                    value={prefs.default_post_visibility ?? "public"}
                    className="w-fit"
                    disabled={update.isPending}
                    onValueChange={(value) =>
                        update.mutate({
                            default_post_visibility: value as DefaultPostVisibilityEnum,
                        })
                    }
                >
                    {visibilityOptions.map((option) => (
                        <Field orientation="horizontal" key={option.value}>
                            <RadioGroupItem
                                value={option.value}
                                id={`visibility-${option.value}`}
                            />
                            <FieldContent>
                                <FieldLabel htmlFor={`visibility-${option.value}`}>
                                    {option.label}
                                </FieldLabel>
                                <FieldDescription>{option.description}</FieldDescription>
                            </FieldContent>
                        </Field>
                    ))}
                </RadioGroup>
            </section>
        </div>
    );
};

export default PreferencePage;
