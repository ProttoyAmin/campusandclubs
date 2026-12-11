import React, { useState } from "react";
import { CardHeader, CardContent } from "design/components/ui/card";
import { Button } from "design/components/ui/button";
import { Input } from "design/components/ui/input";
import { toast } from "design/components/ui/toast";
import { Spinner } from "design/components/ui/spinner";
import { Badge } from "design/components/ui/badge";
import { HugeiconsIcon } from "@hugeicons/react";
import { BadgeInfoIcon, Delete02Icon, PlusIcon, Tick01Icon } from "@hugeicons/core-free-icons";
import NavigateButtons from "@/shared/components/navigate-buttons";
import { usePageHeader } from "@/shared/hooks/use-page-header";
import ResponsiveDialog from "@/shared/components/responsive-dialog";
import { useEmails } from "@/features/user/hooks/user.hooks";
import {
    useAddEmailMutation,
    useChangePrimaryEmailMutation,
    useDeleteEmailMutation,
    useResendEmailVerificationMutation,
    useVerifyAccountEmailMutation,
} from "@/features/user/mutations";
import { OtpVerification, errorMessage } from "@/features/auth/components/otp/otp-verification";
import { timingsFrom } from "@/features/auth/lib/pending-code";
import type { AppError } from "@/settings/app/error";

type CodeStep = { email: string; expiresAt: number | null; resendAt: number };

const toastError = (title: string) => (error: AppError) =>
    toast.add({ title, description: errorMessage(error as never) ?? "Please try again later", timeout: 3000, type: "error" });

/**
 * Account emails: add (with a code), verify a pending one, make primary, remove.
 * The code step uses the same OTP component as sign up and password reset.
 */
const EmailPage = () => {
    const { data: emails } = useEmails();
    const addEmail = useAddEmailMutation();
    const changePrimary = useChangePrimaryEmailMutation();
    const deleteEmail = useDeleteEmailMutation();
    const resendCode = useResendEmailVerificationMutation();
    const verifyCode = useVerifyAccountEmailMutation();

    const [open, setOpen] = useState(false);
    const [newEmail, setNewEmail] = useState("");
    const [codeStep, setCodeStep] = useState<CodeStep | null>(null);
    const pageHeader = usePageHeader();

    React.useEffect(() => {
        const id = pageHeader.push(
            <div className="flex items-center gap-4">
                <NavigateButtons hideForward />
                <h1 className="text-lg font-semibold">Emails</h1>
            </div>,
        );
        return () => pageHeader.pop(id);
    }, [pageHeader.push, pageHeader.pop]);

    const reset = () => {
        setOpen(false);
        setNewEmail("");
        setCodeStep(null);
        verifyCode.reset();
        resendCode.reset();
        addEmail.reset();
    };

    const startCode = (email: string, codeExpiresIn?: number | null) => {
        setCodeStep({ email, ...timingsFrom({ code_expires_in: codeExpiresIn ?? null }) });
        setOpen(true);
    };

    const handleAdd = (email: string) =>
        addEmail.mutate(email, {
            // The server emailed a code as part of adding the address.
            onSuccess: () => startCode(email),
        });

    /** For an address added earlier that was never verified. */
    const handleVerifyExisting = (email: string) =>
        resendCode.mutate(email, {
            onSuccess: ({ data }) => startCode(email, data.code_expires_in),
            onError: toastError("Couldn't send a code"),
        });

    const handleResend = () => {
        if (!codeStep) return;
        resendCode.mutate(codeStep.email, {
            onSuccess: ({ data }) => {
                startCode(codeStep.email, data.code_expires_in);
                toast.add({ title: "We sent a new code.", timeout: 3000, type: "success" });
            },
        });
    };

    const handleVerify = (code: string) =>
        verifyCode.mutate(code, {
            onSuccess: () => {
                toast.add({ title: "Email verified", timeout: 3000, type: "success" });
                reset();
            },
        });

    const handleMakePrimary = (email: string) =>
        changePrimary.mutate(email, {
            onSuccess: () => toast.add({ title: "Primary email changed", timeout: 3000, type: "success" }),
            onError: toastError("Couldn't change the primary email"),
        });

    const handleDelete = (email: string) =>
        deleteEmail.mutate(email, {
            onSuccess: () => toast.add({ title: "Email removed", timeout: 3000, type: "success" }),
            onError: toastError("Couldn't remove the email"),
        });

    return (
        <div className="w-full flex flex-col gap-4">
            <CardHeader>
                <div className="flex flex-col gap-1">
                    <h2 className="text-lg font-semibold">Emails</h2>
                    <p className="text-muted-foreground text-sm">
                        Add, remove or change the primary email address of your account. New addresses
                        must be verified with a code before they can be used.
                    </p>
                </div>
            </CardHeader>
            <CardContent className="flex flex-col gap-4">
                {emails?.data?.map((email) => (
                    <div key={email.id} className="p-4 rounded-md flex flex-col gap-2">
                        <div className="flex gap-2.5 items-center">
                            <span className="text-muted-foreground">{email.email}</span>
                            <Badge
                                variant={email.verified ? "ghost" : "secondary"}
                                className={`w-fit ${email.verified ? "bg-blue-600 text-white" : "bg-orange-600"}`}
                                title={email.verified ? "Verified" : "Not verified"}
                            >
                                <HugeiconsIcon icon={email.verified ? Tick01Icon : BadgeInfoIcon} />
                            </Badge>
                            {email.primary && <span className="text-xs text-muted-foreground">Primary</span>}
                        </div>
                        {!email.primary && (
                            <div className="flex items-center justify-end gap-2">
                                {email.verified ? (
                                    <Button
                                        variant="outline"
                                        size="sm"
                                        disabled={changePrimary.isPending}
                                        onClick={() => handleMakePrimary(email.email)}
                                    >
                                        Make primary
                                    </Button>
                                ) : (
                                    <Button
                                        variant="outline"
                                        size="sm"
                                        disabled={resendCode.isPending}
                                        onClick={() => handleVerifyExisting(email.email)}
                                    >
                                        Verify
                                    </Button>
                                )}
                                <Button
                                    variant="ghost"
                                    size="sm"
                                    className="text-destructive"
                                    aria-label={`Remove ${email.email}`}
                                    disabled={deleteEmail.isPending}
                                    onClick={() => handleDelete(email.email)}
                                >
                                    <HugeiconsIcon icon={Delete02Icon} />
                                </Button>
                            </div>
                        )}
                    </div>
                ))}

                <ResponsiveDialog
                    open={open}
                    onOpenChange={(value) => (value ? setOpen(true) : reset())}
                    trigger={
                        <Button variant="outline" size="lg" className="rounded-full space-x-1.5">
                            <HugeiconsIcon icon={PlusIcon} />
                            <span>Add email</span>
                        </Button>
                    }
                    title={codeStep ? "Verify email" : "Add email"}
                >
                    {codeStep ? (
                        <OtpVerification
                            description={<>Enter the 6-digit code we sent to <span className="text-foreground">{codeStep.email}</span>.</>}
                            onVerify={handleVerify}
                            onResend={handleResend}
                            verifying={verifyCode.isPending}
                            resending={resendCode.isPending}
                            error={verifyCode.error ?? resendCode.error}
                            resendAt={codeStep.resendAt}
                            expiresAt={codeStep.expiresAt}
                        />
                    ) : (
                        <form
                            onSubmit={(e) => {
                                e.preventDefault();
                                if (newEmail.trim()) handleAdd(newEmail.trim());
                            }}
                            className="flex flex-col gap-3"
                        >
                            <Input
                                type="email"
                                value={newEmail}
                                required
                                placeholder="Email"
                                autoComplete="email"
                                onChange={(e) => setNewEmail(e.target.value)}
                            />
                            {addEmail.error && (
                                <p role="alert" className="text-destructive text-sm">{errorMessage(addEmail.error)}</p>
                            )}
                            <Button
                                type="submit"
                                variant="outline"
                                className="w-full rounded-full"
                                disabled={addEmail.isPending}
                            >
                                {addEmail.isPending ? (
                                    <span className="flex items-center gap-2">
                                        <Spinner /> Sending code...
                                    </span>
                                ) : (
                                    "Send code"
                                )}
                            </Button>
                        </form>
                    )}
                </ResponsiveDialog>
            </CardContent>
        </div>
    );
};

export default EmailPage;
