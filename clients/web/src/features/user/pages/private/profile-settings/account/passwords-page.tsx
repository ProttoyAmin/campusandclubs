import React from 'react'
import { usePageHeader } from "@/shared/hooks/use-page-header";
import NavigateButtons from '@/shared/components/navigate-buttons';
import type { ChangePasswordSchemaType } from 'validation/auth';
import ChangePassword from '@/features/auth/components/forms/change-password';
import { useChangePasswordMutation } from '@/features/user/mutations';
import { useRequestPasswordResetMutation } from '@/features/auth/mutations';
import { savePendingCode } from '@/features/auth/lib/pending-code';
import { toast } from 'design/components/ui/toast';
import { useNavigate } from 'react-router-dom';
import { paths } from '@/settings/routes';
import ResponsiveDialog from '@/shared/components/responsive-dialog';
import ForgotPasswordForm from '@/features/auth/components/forms/forgot-password-form';
import { Button } from 'design/components/ui/button';
import TwoFactorSection from '@/features/user/components/security/two-factor-section';
import AccountActions from '@/features/user/components/security/account-actions';
import { useSession } from '@/features/auth/hooks';

const PasswordsPage = () => {
    const [attemptForgotPassword, setAttemptForgotPassword] = React.useState(false);
    const [passwordEditing, setPasswordEditing] = React.useState(false);
    const pageHeader = usePageHeader();
    const passwordChange = useChangePasswordMutation();
    const requestReset = useRequestPasswordResetMutation();
    const navigate = useNavigate();
    const { data: session } = useSession()

    React.useEffect(() => {
        const id = pageHeader.push(
            <div className="flex items-center gap-4">
                <NavigateButtons hideForward />
                <h1 className="text-lg font-semibold">Password & Security</h1>
            </div>
        );
        return () => {
            pageHeader.pop(id)
        };
    }, [pageHeader.push, pageHeader.pop]);

    const handleSubmit = React.useCallback((data: ChangePasswordSchemaType) => {
        passwordChange.mutate(data, {
            onSuccess: (session) => {
                setPasswordEditing(false);
                toast.add({ type: "success", description: "Password changed." });
                // The backend signs every session out after a password change,
                // this one included. Send the user to sign in with the new one.
                if (!session.data.authenticated) {
                    navigate(paths.public.auth.signIn, { replace: true });
                }
            },
            onError: (error) => {
                toast.add({
                    type: "error",
                    description: error.response?.data?.errors?.[0]?.message ?? "Couldn't change the password.",
                });
            },
        });
    }, [passwordChange, navigate]);

    /** Forgot the current password: same code flow as the sign-in page. */
    const handleSendCode = React.useCallback((email: string) => {
        requestReset.mutate(email, {
            onSuccess: ({ data }) => {
                savePendingCode("reset-password", data, { email });
                navigate(paths.public.auth.verifyCode("reset-password"));
            },
        });
    }, [requestReset, navigate]);

    return (
        <>
            <ResponsiveDialog
                open={attemptForgotPassword}
                onOpenChange={() => setAttemptForgotPassword(false)}
            >
                <ForgotPasswordForm
                    pending={requestReset.isPending}
                    serverErrors={requestReset.error?.response?.data || null}
                    onSubmit={handleSendCode}
                />
            </ResponsiveDialog>
            <ResponsiveDialog
                showCloseButton={false}
                open={passwordEditing}
                onOpenChange={() => setPasswordEditing(false)}
            >
                <div className="flex flex-col gap-4">
                    <div className='space-y-1 mb-4'>
                        <h2 className="text-lg font-semibold">Update your password</h2>
                        <p className="text-sm text-muted-foreground">Enter your current password and a new password. You will be logged out and required to sign in again.</p>
                    </div>
                    <ChangePassword
                        pending={passwordChange.isPending}
                        serverErrors={passwordChange.error?.response?.data || null}
                        onSubmit={handleSubmit}
                    />
                    <Button
                        className="w-fit mx-auto"
                        variant="link"
                        disabled={!session.data?.user?.has_usable_password}
                        onClick={() => setAttemptForgotPassword(true)}
                    >
                        Forgot your password
                    </Button>
                </div>
            </ResponsiveDialog>
            <div className="flex gap-1 w-full justify-between items-center mb-6">
                <h2 className="text-md">Password</h2>
                <Button onClick={() => setPasswordEditing(true)} variant='outline' size='lg' className={'px-6'}>Edit</Button>
            </div>
            <TwoFactorSection />
            <AccountActions />
        </>
    )
}

export default PasswordsPage