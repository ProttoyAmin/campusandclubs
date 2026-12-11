import React from "react";
import { Navigate, useNavigate, useParams } from "react-router-dom";
import { CardContent, CardDescription, CardHeader, CardTitle } from "design/components/ui/card";
import { Spinner } from "design/components/ui/spinner";
import { toast } from "design/components/ui/toast";
import { paths } from "@/settings/routes";
import { OtpVerification } from "../../components/otp/otp-verification";
import { useSession } from "../../hooks";
import {
  useConfirmEmailCodeMutation,
  useConfirmLoginCodeMutation,
  useRequestPasswordResetMutation,
  useResendEmailCodeMutation,
  useResendLoginCodeMutation,
  useVerifyPasswordResetCodeMutation,
} from "../../mutations";
import {
  clearPendingCode,
  isCodeFlow,
  readPendingCode,
  refreshPendingCode,
  savePendingCode,
  type CodeFlow,
  type PendingCode,
} from "../../lib/pending-code";
import { nextStepFor } from "../../lib/next-step";
import { safeRedirect } from "../../lib/redirect";
import type { AuthState } from "../../types";

const COPY: Record<CodeFlow, { title: string; description: string; restart: string }> = {
  "verify-email": {
    title: "Verify your email",
    description: "Enter the 6-digit code we emailed you to finish creating your account.",
    restart: paths.public.auth.signUp,
  },
  "reset-password": {
    title: "Reset your password",
    description: "Enter the 6-digit code we emailed you. Then you can choose a new password.",
    restart: paths.public.auth.forgotPassword,
  },
  "login-code": {
    title: "Sign in with a code",
    description: "Enter the 6-digit code we emailed you to sign in.",
    restart: paths.public.auth.signIn,
  },
};

/** Is this flow still waiting for a code on the server? */
function serverIsPending(flow: CodeFlow, state: AuthState | undefined): boolean {
  if (!state) return false;
  if (flow === "verify-email") return state.pending_stage === "verify_email";
  if (flow === "login-code") return state.pending_stage === "login_by_code";
  return Boolean(state.flows.find((f) => f.id === "password_reset_by_code")?.is_pending);
}

function maskEmail(email?: string) {
  if (!email) return null;
  const [name, domain] = email.split("@");
  if (!domain) return email;
  return `${name.slice(0, 2)}${"*".repeat(Math.max(name.length - 2, 1))}@${domain}`;
}

/**
 * The one page for every emailed code: `/auth/verify/:flow`.
 *
 * What was sent (timings, address) comes from `pending-code` storage, so a
 * reload keeps working. If storage is empty, the server session decides: if
 * the flow is still pending there, the user can resend; if not, they are sent
 * back to where the flow starts.
 */
const VerifyCodePage = () => {
  const { flow } = useParams();
  if (!isCodeFlow(flow)) return <Navigate to={paths.public.auth.signIn} replace />;
  return <VerifyCode key={flow} flow={flow} />;
};

const VerifyCode = ({ flow }: { flow: CodeFlow }) => {
  const navigate = useNavigate();
  const { data: session, isLoading: sessionLoading } = useSession();
  // Read after mount: storage does not exist during SSR.
  const [pending, setPending] = React.useState<PendingCode | null | undefined>(undefined);

  React.useEffect(() => setPending(readPendingCode(flow)), [flow]);

  React.useEffect(() => {
    if (pending !== null || sessionLoading) return;
    if (serverIsPending(flow, session?.data)) {
      // We lost the timings (new tab), but the server still has the code.
      setPending({ ...savePendingCode(flow), resendAt: Date.now() });
      return;
    }
    toast.add({ title: "That code request has expired. Please start again.", type: "info" });
    navigate(COPY[flow].restart, { replace: true });
  }, [pending, sessionLoading, session, flow, navigate]);

  const confirmEmail = useConfirmEmailCodeMutation();
  const resendEmail = useResendEmailCodeMutation();
  const confirmLogin = useConfirmLoginCodeMutation();
  const resendLogin = useResendLoginCodeMutation();
  const verifyReset = useVerifyPasswordResetCodeMutation();
  const resendReset = useRequestPasswordResetMutation();

  if (!pending) {
    return (
      <div className="flex justify-center p-10">
        <Spinner className="size-6" />
      </div>
    );
  }

  const finish = (to: string) => {
    clearPendingCode(flow);
    navigate(to, { replace: true });
  };

  const onResent = ({ data }: { data: Parameters<typeof refreshPendingCode>[1] }) => {
    setPending(refreshPendingCode(flow, data));
    toast.add({ title: "We sent you a new code.", type: "success" });
  };

  const actions = {
    "verify-email": {
      verify: (code: string) =>
        confirmEmail.mutate(code, {
          onSuccess: ({ data }) => {
            if (data.authenticated) return finish(safeRedirect(pending.redirectTo));
            toast.add({ title: "Email verified. Please sign in.", type: "success" });
            finish(paths.public.auth.signIn);
          },
        }),
      resend: () => resendEmail.mutate(undefined, { onSuccess: onResent }),
      verifying: confirmEmail.isPending,
      resending: resendEmail.isPending,
      error: confirmEmail.error ?? resendEmail.error,
    },
    "login-code": {
      verify: (code: string) =>
        confirmLogin.mutate(code, {
          onSuccess: (res) => finish(nextStepFor(res.data, pending.redirectTo)),
        }),
      resend: () => resendLogin.mutate(undefined, { onSuccess: onResent }),
      verifying: confirmLogin.isPending,
      resending: resendLogin.isPending,
      error: confirmLogin.error ?? resendLogin.error,
    },
    "reset-password": {
      // Keep the pending entry: the next page still needs to know a reset is under way.
      verify: (code: string) =>
        verifyReset.mutate(code, {
          onSuccess: () => navigate(paths.public.auth.resetPassword, { replace: true }),
        }),
      // There is no resend endpoint for resets: asking again issues a new code.
      resend: pending.email
        ? () => resendReset.mutate(pending.email!, { onSuccess: onResent })
        : undefined,
      verifying: verifyReset.isPending,
      resending: resendReset.isPending,
      error: verifyReset.error ?? resendReset.error,
    },
  }[flow];

  const email = maskEmail(pending.email);

  return (
    <>
      <CardHeader>
        <CardTitle>{COPY[flow].title}</CardTitle>
        <CardDescription>
          {COPY[flow].description}
          {email && <> Sent to <span className="text-foreground">{email}</span>.</>}
        </CardDescription>
      </CardHeader>
      <CardContent>
        <OtpVerification
          onVerify={actions.verify}
          onResend={actions.resend}
          verifying={actions.verifying}
          resending={actions.resending}
          error={actions.error}
          resendAt={pending.resendAt}
          expiresAt={pending.expiresAt}
          resendsLeft={pending.resendsLeft}
        />
      </CardContent>
    </>
  );
};

export default VerifyCodePage;
