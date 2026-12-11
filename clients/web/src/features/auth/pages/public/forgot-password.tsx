import { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { usePageHeader } from "@/shared/hooks/use-page-header";
import NavigateButtons from "@/shared/components/navigate-buttons";
import { paths } from "@/settings/routes";
import ForgotPasswordForm from "../../components/forms/forgot-password-form";
import { useRequestPasswordResetMutation } from "../../mutations";
import { savePendingCode } from "../../lib/pending-code";

/**
 * Step 1 of password reset. The server answers the same way whether or not
 * the email has an account, so this page never reveals who is registered.
 */
const ForgotPasswordPage = () => {
  const requestReset = useRequestPasswordResetMutation();
  const pageHeader = usePageHeader();
  const navigate = useNavigate();

  useEffect(() => {
    const id = pageHeader.push(<NavigateButtons hideForward />);
    return () => pageHeader.pop(id);
  }, [pageHeader.push, pageHeader.pop]);

  const onSubmit = (email: string) => {
    requestReset.mutate(email, {
      onSuccess: ({ data }) => {
        savePendingCode("reset-password", data, { email });
        navigate(paths.public.auth.verifyCode("reset-password"), { replace: true });
      },
    });
  };

  return (
    <ForgotPasswordForm
      onSubmit={onSubmit}
      pending={requestReset.isPending}
      serverErrors={requestReset.error?.response?.data ?? null}
    />
  );
};

export default ForgotPasswordPage;
