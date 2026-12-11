import React from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { CardContent, CardDescription, CardHeader, CardTitle } from "design/components/ui/card";
import { Button } from "design/components/ui/button";
import { Field, FieldDescription, FieldGroup } from "design/components/ui/field";
import { Input } from "design/components/ui/input";
import { Spinner } from "design/components/ui/spinner";
import { paths } from "@/settings/routes";
import { OtpVerification, errorMessage } from "../../components/otp/otp-verification";
import { useSession } from "../../hooks";
import { useTwoFactorAuthenticateMutation } from "../../mutations";
import { nextStepFor } from "../../lib/next-step";

/**
 * The second sign-in step when two-factor sign-in is on
 * (`pending_stage` "mfa_authenticate"): the 6-digit code from the
 * authenticator app, or one of the saved backup codes.
 */
const TwoFactorPage = () => {
  const navigate = useNavigate();
  const { data: session, isLoading } = useSession();
  const authenticate = useTwoFactorAuthenticateMutation();
  const [useBackupCode, setUseBackupCode] = React.useState(false);
  const [backupCode, setBackupCode] = React.useState("");

  const submit = (code: string) =>
    authenticate.mutate(code.trim(), {
      onSuccess: (next) => navigate(nextStepFor(next.data), { replace: true }),
    });

  if (isLoading) {
    return (
      <div className="flex justify-center p-10">
        <Spinner className="size-6" />
      </div>
    );
  }
  // Nothing pending (expired, or already signed in): start from sign in.
  if (session && session.data.pending_stage !== "mfa_authenticate") {
    return <Navigate to={nextStepFor(session.data)} replace />;
  }

  return (
    <>
      <CardHeader>
        <CardTitle>Two-factor sign-in</CardTitle>
        <CardDescription>
          {useBackupCode
            ? "Enter one of the backup codes you saved. Each code works once."
            : "Enter the 6-digit code from your authenticator app."}
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        {useBackupCode ? (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (backupCode.trim()) submit(backupCode);
            }}
          >
            <FieldGroup>
              <Field data-invalid={authenticate.isError}>
                <Input
                  placeholder="Backup code"
                  autoComplete="one-time-code"
                  autoFocus
                  value={backupCode}
                  onChange={(e) => setBackupCode(e.target.value)}
                />
                {authenticate.isError && (
                  <FieldDescription role="alert" className="text-destructive">
                    {errorMessage(authenticate.error)}
                  </FieldDescription>
                )}
              </Field>
              <Button
                type="submit"
                variant="glass"
                size="lg"
                className="rounded-full"
                disabled={authenticate.isPending || !backupCode.trim()}
              >
                {authenticate.isPending && <Spinner className="size-4" data-icon="inline-start" />}
                Sign in
              </Button>
            </FieldGroup>
          </form>
        ) : (
          <OtpVerification
            onVerify={submit}
            verifying={authenticate.isPending}
            error={authenticate.error}
            submitLabel="Sign in"
          />
        )}
        <Button
          type="button"
          variant="link"
          className="w-fit mx-auto"
          onClick={() => {
            authenticate.reset();
            setUseBackupCode((v) => !v);
          }}
        >
          {useBackupCode ? "Use the authenticator app" : "Use a backup code instead"}
        </Button>
        <Button
          type="button"
          variant="ghost"
          className="w-fit mx-auto rounded-full"
          onClick={() => navigate(paths.public.auth.signIn, { replace: true })}
        >
          Back to sign in
        </Button>
      </CardContent>
    </>
  );
};

export default TwoFactorPage;
