/**
 * A reusable "compose an email" form: To (picked recipients), Cc, Bcc,
 * Subject, Body. The sender is whoever is signed in, shown read-only.
 *
 * The parent owns the form through `useSendEmailForm`, so it can read every
 * state it needs for its own buttons and preview:
 *
 *   const form = useSendEmailForm({ to: members.map((m) => m.id) });
 *   const draft = form.watch();                 // live values, for a preview
 *   form.formState.isDirty / isValid / isSubmitting
 *   <SendEmailForm id="send-email" form={form} recipients={...} onSubmit={send} />
 *   <button type="submit" form="send-email">Send</button>
 *
 * Inside a ResponsiveDialog, unsaved changes make closing ask first.
 */
import React from "react";
import { Controller, useForm, type UseFormReturn } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { XIcon } from "lucide-react";
import { sendEmailSchema, SEND_EMAIL_LIMITS, type SendEmailInput, type SendEmailOutput } from "validation/club";
import { Field, FieldError, FieldGroup, FieldLabel } from "design/components/ui/field";
import { Input } from "design/components/ui/input";
import { Textarea } from "design/components/ui/textarea";
import { Badge } from "design/components/ui/badge";
import { Button } from "design/components/ui/button";
import { useDirtyGuard } from "@/shared/hooks/use-form-dialog";
import { EmailListInput } from "./email-list-input";

export type EmailRecipientOption = {
    id: string;
    label: string;
    /** e.g. their email or role, shown next to the label */
    description?: string;
};

export type SendEmailForm = UseFormReturn<SendEmailInput, unknown, SendEmailOutput>;

const EMPTY: SendEmailInput = { to: [], cc: [], bcc: [], subject: "", body: "" };

/** The compose form's state. `defaults` become the "not dirty" baseline. */
export function useSendEmailForm(defaults: Partial<SendEmailInput> = {}): SendEmailForm {
    return useForm<SendEmailInput, unknown, SendEmailOutput>({
        resolver: zodResolver(sendEmailSchema),
        mode: "onChange",
        defaultValues: { ...EMPTY, ...defaults },
    });
}

type SendEmailFormProps = {
    /** The <form> id, so buttons outside it can submit it (`form={id}`). */
    id: string;
    form: SendEmailForm;
    /** Everyone who can be in To. Removing a chip only drops them from this email. */
    recipients: EmailRecipientOption[];
    onSubmit: (values: SendEmailOutput) => void | Promise<void>;
    sender?: { name: string; email?: string };
    /** Show the Cc / Bcc rows from the start (otherwise behind a toggle). */
    showCopies?: boolean;
    disabled?: boolean;
    className?: string;
};

/** A field's own message, or the first message of its items (array fields). */
function firstMessage(error: unknown): string | undefined {
    if (!error || typeof error !== "object") return undefined;
    const e = error as { message?: string; root?: { message?: string } } & Record<string, unknown>;
    if (e.message) return e.message;
    if (e.root?.message) return e.root.message;
    for (const value of Object.values(e)) {
        const nested = firstMessage(value);
        if (nested) return nested;
    }
    return undefined;
}

export function SendEmailForm({
    id,
    form,
    recipients,
    onSubmit,
    sender,
    showCopies = false,
    disabled,
    className,
}: SendEmailFormProps) {
    useDirtyGuard(form.formState.isDirty, id);
    const [copiesOpen, setCopiesOpen] = React.useState(showCopies);
    const byId = React.useMemo(() => new Map(recipients.map((r) => [r.id, r])), [recipients]);
    const { errors } = form.formState;
    const copiesHaveValues = (form.watch("cc")?.length ?? 0) + (form.watch("bcc")?.length ?? 0) > 0;

    const badIndexes = (name: "cc" | "bcc") => {
        const list = errors[name];
        if (!Array.isArray(list)) return [];
        return list.flatMap((e, i) => (e ? [i] : []));
    };
    const listMessage = (name: "cc" | "bcc") => {
        const list = errors[name];
        if (!list) return undefined;
        if (Array.isArray(list)) return list.find(Boolean)?.message;
        return list.message;
    };

    return (
        <form id={id} onSubmit={form.handleSubmit(onSubmit)} className={className} noValidate>
            <FieldGroup>
                {sender && (
                    <Field orientation="horizontal">
                        <FieldLabel>From</FieldLabel>
                        <span className="text-sm text-muted-foreground">
                            {sender.name}
                            {sender.email ? ` <${sender.email}>` : ""}
                        </span>
                    </Field>
                )}

                <Controller
                    name="to"
                    control={form.control}
                    render={({ field, fieldState }) => (
                        <Field data-invalid={fieldState.invalid}>
                            <FieldLabel>
                                To <span className="text-muted-foreground">({field.value.length})</span>
                            </FieldLabel>
                            <div className="flex max-h-28 flex-wrap gap-1 overflow-y-auto">
                                {field.value.map((recipientId) => {
                                    const recipient = byId.get(recipientId);
                                    return (
                                        <Badge key={recipientId} variant="secondary" className="gap-1" title={recipient?.description}>
                                            {recipient?.description ?? recipientId}
                                            {!disabled && (
                                                <button
                                                    type="button"
                                                    aria-label={`Remove ${recipient?.label ?? recipientId}`}
                                                    onClick={() =>
                                                        field.onChange(field.value.filter((v) => v !== recipientId))
                                                    }
                                                >
                                                    <XIcon className="size-3" />
                                                </button>
                                            )}
                                        </Badge>
                                    );
                                })}
                            </div>
                            {fieldState.error && <FieldError>{firstMessage(fieldState.error)}</FieldError>}
                        </Field>
                    )}
                />

                {copiesOpen || copiesHaveValues ? (
                    (["cc", "bcc"] as const).map((name) => (
                        <Controller
                            key={name}
                            name={name}
                            control={form.control}
                            render={({ field, fieldState }) => (
                                <Field data-invalid={fieldState.invalid}>
                                    <FieldLabel htmlFor={`${id}-${name}`}>{name === "cc" ? "Cc" : "Bcc"}</FieldLabel>
                                    <EmailListInput
                                        id={`${id}-${name}`}
                                        value={field.value ?? []}
                                        onChange={field.onChange}
                                        onBlur={field.onBlur}
                                        disabled={disabled}
                                        invalid={fieldState.invalid}
                                        invalidIndexes={badIndexes(name)}
                                        placeholder={`Add up to ${SEND_EMAIL_LIMITS.copies} addresses`}
                                    />
                                    {listMessage(name) && <FieldError>{listMessage(name)}</FieldError>}
                                </Field>
                            )}
                        />
                    ))
                ) : (
                    <Button type="button" variant="link" size="xs" className="self-start px-0" onClick={() => setCopiesOpen(true)}>
                        Add Cc / Bcc
                    </Button>
                )}

                <Controller
                    name="subject"
                    control={form.control}
                    render={({ field, fieldState }) => (
                        <Field data-invalid={fieldState.invalid}>
                            <FieldLabel htmlFor={`${id}-subject`}>Subject</FieldLabel>
                            <Input
                                {...field}
                                id={`${id}-subject`}
                                disabled={disabled}
                                aria-invalid={fieldState.invalid}
                                maxLength={SEND_EMAIL_LIMITS.subject}
                                autoComplete="off"
                            />
                            {fieldState.error && <FieldError errors={[fieldState.error]} />}
                        </Field>
                    )}
                />

                <Controller
                    name="body"
                    control={form.control}
                    render={({ field, fieldState }) => (
                        <Field data-invalid={fieldState.invalid}>
                            <FieldLabel htmlFor={`${id}-body`}>Message</FieldLabel>
                            <Textarea
                                {...field}
                                id={`${id}-body`}
                                disabled={disabled}
                                aria-invalid={fieldState.invalid}
                                rows={10}
                                maxLength={SEND_EMAIL_LIMITS.body}
                                placeholder="Plain text. Line breaks are kept."
                            />
                            {fieldState.error && <FieldError errors={[fieldState.error]} />}
                        </Field>
                    )}
                />
            </FieldGroup>
        </form>
    );
}

export default SendEmailForm;
