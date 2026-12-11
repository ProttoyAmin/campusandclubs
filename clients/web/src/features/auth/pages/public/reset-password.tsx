import { useNavigate } from "react-router-dom";
import { CardContent, CardDescription, CardHeader, CardTitle } from "design/components/ui/card";
import { toast } from "design/components/ui/toast";
import type { ResetPasswordSchemaType } from "validation/auth";
import { paths } from "@/settings/routes";
import ResetPasswordForm from "../../components/forms/reset-password";
import { useConfirmPasswordResetMutation } from "../../mutations";
import { clearPendingCode } from "../../lib/pending-code";
import { nextStepFor } from "../../lib/next-step";

/**
 * Step 3 of password reset: the code was confirmed on the code page and the
 * server remembers that in the session, so only the new password is sent.
 * The backend signs the user in afterwards (ACCOUNT_LOGIN_ON_PASSWORD_RESET).
 */
const ResetPasswordPage = () => {
  const confirmReset = useConfirmPasswordResetMutation();
  const navigate = useNavigate();

  const handleSubmit = (data: ResetPasswordSchemaType) => {
    confirmReset.mutate(
      { password1: data.password, password2: data.re_password },
      {
        onSuccess: (session) => {
          clearPendingCode("reset-password");
          toast.add({ title: "Your password was changed.", type: "success" });
          navigate(nextStepFor(session.data), { replace: true });
        },
        onError: (error) => {
          // 409: the reset expired or was never confirmed. Start over.
          if (error.response?.status === 409) {
            clearPendingCode("reset-password");
            toast.add({ title: error.response.data.errors?.[0]?.message ?? "Please request a new code.", type: "info" });
            navigate(paths.public.auth.forgotPassword, { replace: true });
          }
        },
      },
    );
  };

  return (
    <>
      <CardHeader>
        <CardTitle>Choose a new password</CardTitle>
        <CardDescription>You'll be signed in here once it's saved. Your other devices will be signed out.</CardDescription>
      </CardHeader>
      <CardContent>
        <ResetPasswordForm
          onSubmit={handleSubmit}
          pending={confirmReset.isPending}
          serverErrors={confirmReset.error?.response?.data ?? null}
        />
      </CardContent>
    </>
  );
};

export default ResetPasswordPage;
