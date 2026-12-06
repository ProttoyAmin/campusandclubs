import { PrivacyOptions, JoinModeOptions, ALLOWED_ACCESS_BY_PRIVACY } from "validation/club";
import {
    Field,
    FieldContent,
    FieldDescription,
    FieldError,
    FieldGroup,
    FieldLabel,
    FieldTitle,
} from "design/components/ui/field";
import { Controller, type UseFormReturn } from "react-hook-form";
import { formatLabel } from "@/utils/format-label";
import { useComponentId } from "@/shared/hooks/id";
import { RadioGroup, RadioGroupItem } from "design/components/ui/radio-group";
import type { ClubPrivacyUpdate } from "@/features/club/http/club.http";

export type PrivacySecurityValues = ClubPrivacyUpdate;

type PrivacySecurityFormProps = {
    /** Owned by the page, so it can reset, submit and set server errors. */
    form: UseFormReturn<PrivacySecurityValues>;
    onSubmit: (data: PrivacySecurityValues) => void;
    disabled?: boolean;
};

const ACCESS_DESCRIPTIONS: Record<PrivacySecurityValues["access"], string> = {
    instant: "Anyone can join this club.",
    application: "Anyone can apply to join this club.",
    invite_only: "Only invited members can join this club.",
};

const PRIVACY_DESCRIPTIONS: Record<PrivacySecurityValues["privacy"], string> = {
    public: "Anyone can see this club and join this club.",
    private: "Anyone can see this club, but cannot join directly without a membership application",
    secret: "Secret clubs cannot be found by searching.",
};

const PrivacySecurityForm = ({ form, onSubmit, disabled }: PrivacySecurityFormProps) => {
    const formId = useComponentId("settings-form");
    const {
        control,
        handleSubmit,
        watch,
        getValues,
        setValue,
        formState: { errors },
    } = form;
    const privacy = watch("privacy");

    return (
        <form id={formId} onSubmit={handleSubmit(onSubmit)}>
            <FieldGroup>
                <Controller
                    name="privacy"
                    control={control}
                    render={({ field }) => (
                        <>
                            <FieldLabel>Privacy</FieldLabel>
                            <FieldDescription>
                                Your club privacy is how we manage the visibility of your club.
                            </FieldDescription>
                            <RadioGroup
                                value={field.value}
                                onValueChange={(next) => {
                                    field.onChange(next);
                                    // Keep access valid: switch to the first one this privacy allows.
                                    const allowed: readonly string[] | undefined =
                                        ALLOWED_ACCESS_BY_PRIVACY[next as PrivacySecurityValues["privacy"]];
                                    if (allowed && !allowed.includes(getValues("access"))) {
                                        setValue("access", allowed[0] as PrivacySecurityValues["access"], {
                                            shouldDirty: true,
                                            shouldValidate: true,
                                        });
                                    }
                                }}
                                aria-labelledby={field.name}
                                disabled={disabled}
                            >
                                {PrivacyOptions.map((option) => (
                                    <FieldLabel key={option} htmlFor={`privacy-${option}`}>
                                        <Field orientation="horizontal" className={"rounded-xl"}>
                                            <FieldContent>
                                                <FieldTitle>{formatLabel(option)}</FieldTitle>
                                                <FieldDescription>{PRIVACY_DESCRIPTIONS[option]}</FieldDescription>
                                            </FieldContent>
                                            <RadioGroupItem value={option} id={`privacy-${option}`} />
                                        </Field>
                                    </FieldLabel>
                                ))}
                            </RadioGroup>
                            {errors.privacy && <FieldError errors={[errors.privacy]} />}
                        </>
                    )}
                />

                <Controller
                    name="access"
                    control={control}
                    render={({ field }) => (
                        <>
                            <FieldLabel>Access</FieldLabel>
                            <FieldDescription>
                                Access depends on your privacy. Public clubs allow instant or application
                                access, private clubs application or invite only, and secret clubs are always
                                invite only.
                            </FieldDescription>
                            <RadioGroup
                                value={field.value}
                                onValueChange={field.onChange}
                                aria-labelledby={field.name}
                                disabled={disabled}
                            >
                                {JoinModeOptions.map((option) => {
                                    const allowedForPrivacy: readonly string[] | undefined = ALLOWED_ACCESS_BY_PRIVACY[privacy];
                                    const allowed = allowedForPrivacy?.includes(option) ?? true;
                                    return (
                                        <FieldLabel key={option} htmlFor={`access-${option}`}>
                                            <Field
                                                orientation="horizontal"
                                                className={`rounded-xl ${allowed ? "" : "opacity-50"}`}
                                            >
                                                <FieldContent>
                                                    <FieldTitle>{formatLabel(option)}</FieldTitle>
                                                    <FieldDescription>{ACCESS_DESCRIPTIONS[option]}</FieldDescription>
                                                </FieldContent>
                                                <RadioGroupItem
                                                    value={option}
                                                    id={`access-${option}`}
                                                    disabled={!allowed}
                                                />
                                            </Field>
                                        </FieldLabel>
                                    );
                                })}
                            </RadioGroup>
                            {errors.access && <FieldError errors={[errors.access]} />}
                        </>
                    )}
                />

                {errors.root?.server && <FieldError errors={[errors.root.server]} />}
            </FieldGroup>
        </form>
    );
};

export default PrivacySecurityForm;
