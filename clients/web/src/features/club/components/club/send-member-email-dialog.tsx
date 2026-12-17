/**
 * Email the selected members: compose form on the left, live preview on the
 * right (desktop). On mobile it's a drawer, and the preview is a button that
 * opens a second drawer from the top.
 *
 * All the state a header or footer needs is in `SendEmailDialogState`; pass
 * `renderHeader` / `renderFooter` to put your own buttons there (schedule,
 * save as draft...). Inside those, `state.requestClose()` closes through the
 * "discard changes?" guard and `state.formId` submits the form
 * (`<Button type="submit" form={state.formId}>`).
 */
import React from "react";
import { Button } from "design/components/ui/button";
import { Drawer, DrawerContent, DrawerHeader, DrawerTitle } from "design/components/ui/drawer";
import { toast } from "design/components/ui/toast";
import ResponsiveDialog from "@/shared/components/responsive-dialog";
import { useFormDialog } from "@/shared/hooks/use-form-dialog";
import { useMediaQuery } from "@/shared/hooks/use-media-query";
import { SendEmailForm, useSendEmailForm, type EmailRecipientOption } from "@/components/forms/email/send-email-form";
import EmailPreview from "@/components/email/email-preview";
import { apiErrorMessage } from "@/features/club/components/forms/settings-save-bar";
import { useClubEmailPreview } from "@/features/club/hooks/email.hooks";
import { useSendClubEmailMutation } from "@/features/club/mutations";
import type { Member } from "@/features/club/http/membership.http";
import type { ClubEmail } from "@/features/club/types/email";
import type { SendEmailOutput } from "validation/club";

const FORM_ID = "send-member-email-form";

export type SendEmailDialogState = {
    formId: string;
    isDesktop: boolean;
    /** The email is being sent. */
    isPending: boolean;
    isDirty: boolean;
    isValid: boolean;
    recipientCount: number;
    preview: {
        /** Mobile: the top drawer is open. Always false on desktop (it's inline). */
        open: boolean;
        setOpen: (open: boolean) => void;
        isLoading: boolean;
        isRefreshing: boolean;
        error: string | null;
    };
    /** Close, asking first if the draft has changes. */
    requestClose: () => void;
    /** Submit the form (same as a submit button with `form={formId}`). */
    submit: () => void;
};

/** What the dialog needs of a member. */
export type EmailableMember = Pick<Member, "username"> & { id: string | number; email?: string | null };

type SendMemberEmailDialogProps = {
    open: boolean;
    onOpenChange: (open: boolean) => void;
    clubSlug: string;
    /** The members the email goes to (they become the To list). */
    members: EmailableMember[];
    /** Send as a unit email: the server checks the members are in these
     * units, so a unit lead can email their unit. */
    unitIds?: number[];
    sender?: { name: string; email?: string };
    /** Called after the email is queued; the dialog closes itself. */
    onSent?: (email: ClubEmail) => void;
    renderHeader?: (state: SendEmailDialogState) => React.ReactNode;
    renderFooter?: (state: SendEmailDialogState) => React.ReactNode;
};

export function SendMemberEmailDialog({
    open,
    onOpenChange,
    clubSlug,
    members,
    unitIds,
    sender,
    onSent,
    renderHeader,
    renderFooter,
}: SendMemberEmailDialogProps) {
    const isDesktop = useMediaQuery("(min-width: 768px)");
    const [previewOpen, setPreviewOpen] = React.useState(false);
    // Membership ids come from the API as numbers; the form and payload use strings.
    const memberIds = React.useMemo(() => members.map((m) => String(m.id)), [members]);
    const form = useSendEmailForm({ to: memberIds });

    // A fresh draft for whoever is selected each time the dialog opens.
    React.useEffect(() => {
        if (!open) return;
        form.reset({ to: memberIds, cc: [], bcc: [], subject: "", body: "" });
        setPreviewOpen(false);
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [open]);

    const recipients = React.useMemo<EmailRecipientOption[]>(
        () => members.map((m) => ({ id: String(m.id), label: m.username, description: m.email || undefined })),
        [members],
    );

    const subject = form.watch("subject") ?? "";
    const body = form.watch("body") ?? "";
    const preview = useClubEmailPreview(clubSlug, { subject, body }, {
        enabled: open && (isDesktop || previewOpen) && Boolean(subject || body),
    });

    const send = useSendClubEmailMutation(clubSlug);
    const handleSubmit = async (values: SendEmailOutput) => {
        try {
            const { email, message } = await send.mutateAsync({
                subject: values.subject,
                body: values.body,
                member_ids: values.to,
                ...(unitIds?.length ? { unit_ids: unitIds } : {}),
                cc: values.cc,
                bcc: values.bcc,
            });
            toast.add({ title: message || "Email queued", type: "success" });
            form.reset(values); // not dirty any more, so closing won't ask
            onOpenChange(false);
            onSent?.(email);
        } catch (error) {
            toast.add({ title: "Couldn't send the email", description: apiErrorMessage(error), type: "error" });
        }
    };

    const baseState = {
        formId: FORM_ID,
        isDesktop,
        isPending: send.isPending,
        isDirty: form.formState.isDirty,
        isValid: form.formState.isValid,
        recipientCount: form.watch("to")?.length ?? 0,
        preview: {
            open: !isDesktop && previewOpen,
            setOpen: setPreviewOpen,
            isLoading: preview.isLoading,
            isRefreshing: preview.isFetching && !preview.isLoading,
            error: preview.error ? apiErrorMessage(preview.error, "Couldn't load the preview.") : null,
        },
        submit: () => void form.handleSubmit(handleSubmit)(),
    };

    const previewView = (
        <EmailPreview
            subject={preview.data?.subject ?? subject}
            html={subject || body ? preview.data?.html : undefined}
            isLoading={baseState.preview.isLoading}
            isRefreshing={baseState.preview.isRefreshing}
            error={baseState.preview.error}
            className="h-full"
        />
    );

    return (
        <ResponsiveDialog
            open={open}
            onOpenChange={onOpenChange}
            size="xl"
            showCloseButton={false}
            discardCopy={{ title: "Discard this email?", description: "Your draft will be lost." }}
            title={<Slot render={renderHeader ?? DefaultHeader} state={baseState} close={() => onOpenChange(false)} />}
            footer={<Slot render={renderFooter ?? DefaultFooter} state={baseState} close={() => onOpenChange(false)} />}
            contentClassName="flex flex-col"
            bodyClassName="min-h-0 flex-1 overflow-y-auto"
        >
            <div className="grid min-h-0 flex-1 gap-6 md:grid-cols-2">
                <div className="min-h-0 overflow-y-auto md:pr-2">
                    <SendEmailForm
                        id={FORM_ID}
                        form={form}
                        recipients={recipients}
                        sender={sender}
                        onSubmit={handleSubmit}
                        disabled={send.isPending}
                    />
                </div>
                {isDesktop && <div className="min-h-0">{previewView}</div>}
            </div>

            {!isDesktop && (
                <Drawer open={previewOpen} onOpenChange={setPreviewOpen} swipeDirection="up" showSwipeHandle>
                    <DrawerContent className="h-[85vh] bg-background">
                        <DrawerHeader>
                            <DrawerTitle>Preview</DrawerTitle>
                        </DrawerHeader>
                        <div className="min-h-0 flex-1 p-4">{previewView}</div>
                    </DrawerContent>
                </Drawer>
            )}
        </ResponsiveDialog>
    );
}

/** Renders a header/footer inside the dialog, where the dirty guard lives. */
function Slot({
    render,
    state,
    close,
}: {
    render: (state: SendEmailDialogState) => React.ReactNode;
    state: Omit<SendEmailDialogState, "requestClose">;
    close: () => void;
}) {
    const guard = useFormDialog();
    const full: SendEmailDialogState = { ...state, requestClose: () => guard.requestClose(close) };
    return <>{render(full)}</>;
}

/* Placeholder header and footer: replace them through renderHeader / renderFooter. */

function DefaultHeader(state: SendEmailDialogState) {
    return (
        <div className="flex items-center justify-between gap-2">
            <Button type="button" variant="outline" size="sm" onClick={state.requestClose}>
                Cancel
            </Button>
            <span className="text-base font-semibold">New email</span>
            {state.isDesktop ? (
                <span className="w-16" />
            ) : (
                <Button type="button" variant="ghost" size="sm" onClick={() => state.preview.setOpen(true)}>
                    Preview
                </Button>
            )}
        </div>
    );
}

function DefaultFooter(state: SendEmailDialogState) {
    return (
        <Button type="submit" variant="outline" form={state.formId} disabled={state.isPending || state.recipientCount === 0} className="w-full rounded-full" size="lg">
            {state.isPending ? "Sending..." : `Send to ${state.recipientCount}`}
        </Button>
    );
}

export default SendMemberEmailDialog;
