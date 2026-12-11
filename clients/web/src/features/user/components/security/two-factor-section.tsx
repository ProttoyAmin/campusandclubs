import React from "react";
import type { AuthenticatorSetup } from "@campus/api";
import { Badge } from "design/components/ui/badge";
import { Button } from "design/components/ui/button";
import { Spinner } from "design/components/ui/spinner";
import { toast } from "design/components/ui/toast";
import ResponsiveDialog from "@/shared/components/responsive-dialog";
import { OtpVerification, errorMessage } from "@/features/auth/components/otp/otp-verification";
import { useSession } from "@/features/auth/hooks";
import { useTwoFactorStatus } from "../../hooks/settings.hooks";
import {
  useActivateAuthenticatorMutation,
  useBeginAuthenticatorMutation,
  useDeactivateAuthenticatorMutation,
  useRecoveryCodesMutation,
  useRegenerateRecoveryCodesMutation,
} from "../../mutations/settings";
import BackupCodes from "./backup-codes";
import { useReauthentication } from "./reauthentication";

type Dialog =
  | { kind: "setup"; setup: AuthenticatorSetup }
  | { kind: "codes"; codes: string[]; title: string; description: string }
  | { kind: "turn-off" }
  | null;

const showError = (error: unknown) =>
  toast.add({ type: "error", description: errorMessage(error as Error) ?? "Something went wrong." });

/**
 * Two-factor sign-in on Password & Security: turn it on with an
 * authenticator app (scan, enter a code, save the backup codes), see or
 * renew the backup codes, turn it off.
 */
const TwoFactorSection = () => {
  const { data: status, isLoading } = useTwoFactorStatus();
  const { data: session } = useSession();
  const username = session?.data.user?.username;
  const reauth = useReauthentication();
  const [dialog, setDialog] = React.useState<Dialog>(null);

  const begin = useBeginAuthenticatorMutation();
  const activate = useActivateAuthenticatorMutation();
  const deactivate = useDeactivateAuthenticatorMutation();
  const viewCodes = useRecoveryCodesMutation();
  const regenerate = useRegenerateRecoveryCodesMutation();

  const turnOn = () =>
    reauth
      .run(() => begin.mutateAsync())
      .then((setup) => setup && setDialog({ kind: "setup", setup }))
      .catch(showError);

  const confirmCode = (code: string) =>
    reauth
      .run(() => activate.mutateAsync(code))
      .then((codes) => {
        if (!codes) return;
        toast.add({ type: "success", description: "Two-factor sign-in is on." });
        setDialog({
          kind: "codes",
          codes: codes.codes,
          title: "Save your backup codes",
          description: "If you lose your phone, each of these codes signs you in once.",
        });
      })
      .catch(() => undefined); // shown under the code input

  const showCodes = () =>
    reauth
      .run(() => viewCodes.mutateAsync())
      .then((codes) => codes && setDialog({
        kind: "codes",
        codes: codes.codes,
        title: "Your backup codes",
        description: `${codes.unused_count} of ${codes.total_count} still unused.`,
      }))
      .catch(showError);

  const renewCodes = () =>
    reauth
      .run(() => regenerate.mutateAsync())
      .then((codes) => codes && setDialog({
        kind: "codes",
        codes: codes.codes,
        title: "New backup codes",
        description: "Your old codes no longer work. Save these ones.",
      }))
      .catch(showError);

  const turnOff = () =>
    reauth
      .run(() => deactivate.mutateAsync())
      .then((next) => {
        if (!next) return;
        setDialog(null);
        toast.add({ type: "success", description: "Two-factor sign-in is off." });
      })
      .catch(showError);

  return (
    <>
      {reauth.dialog}

      <div className="flex gap-1 w-full justify-between items-center mb-6">
        <h2 className="text-md flex flex-col items-start">
          <span className="flex items-center gap-2">
            Two-factor sign-in
            {status?.enabled && <Badge variant="secondary">On</Badge>}
          </span>
          <span className="text-sm text-muted-foreground">
            {status?.enabled
              ? `Signing in also asks for a code from your authenticator app. ${status.recovery_codes_left} backup code(s) left.`
              : "Ask for a code from an authenticator app after your password."}
          </span>
        </h2>
        {isLoading ? (
          <Spinner />
        ) : status?.enabled ? (
          <Button variant="outline" size="lg" className="px-6" onClick={() => setDialog({ kind: "turn-off" })}>
            Turn off
          </Button>
        ) : (
          <Button variant="outline" size="lg" className="px-6" disabled={begin.isPending} onClick={turnOn}>
            {begin.isPending && <Spinner data-icon="inline-start" />}
            Turn on
          </Button>
        )}
      </div>

      {status?.enabled && (
        <div className="flex gap-1 w-full justify-between items-center mb-6">
          <h2 className="text-md flex flex-col items-start">
            Backup codes
            <span className="text-sm text-muted-foreground">Sign in when you can't use your authenticator app.</span>
          </h2>
          <div className="flex gap-2">
            <Button variant="ghost" disabled={viewCodes.isPending} onClick={showCodes}>
              View
            </Button>
            <Button variant="outline" disabled={regenerate.isPending} onClick={renewCodes}>
              New codes
            </Button>
          </div>
        </div>
      )}

      {/* Scan the QR code, then enter the first code */}
      <ResponsiveDialog
        open={dialog?.kind === "setup"}
        onOpenChange={(open) => !open && setDialog(null)}
        guardDirty={false}
        title="Set up your authenticator app"
        description="Scan the QR code with Google Authenticator, 1Password, Authy or a similar app, then enter the 6-digit code it shows."
      >
        {dialog?.kind === "setup" && (
          <div className="flex flex-col items-center gap-4">
            {dialog.setup.qr_svg ? (
              <div
                className="size-48 rounded-lg bg-white p-2 [&_svg]:size-full"
                // The SVG is built by our backend from the otpauth:// link.
                dangerouslySetInnerHTML={{ __html: dialog.setup.qr_svg }}
              />
            ) : null}
            <div className="text-center text-sm">
              <p className="text-muted-foreground">Can't scan? Enter this key in the app:</p>
              <p className="font-mono tracking-wider select-all break-all">{dialog.setup.secret}</p>
            </div>
            <OtpVerification
              onVerify={confirmCode}
              verifying={activate.isPending}
              error={activate.error}
              submitLabel="Turn on"
            />
          </div>
        )}
      </ResponsiveDialog>

      {/* Backup codes, with Save and Copy */}
      <ResponsiveDialog
        open={dialog?.kind === "codes"}
        onOpenChange={(open) => !open && setDialog(null)}
        guardDirty={false}
        title={dialog?.kind === "codes" ? dialog.title : undefined}
        description={dialog?.kind === "codes" ? dialog.description : undefined}
      >
        {dialog?.kind === "codes" && (
          <div className="flex flex-col gap-4">
            <BackupCodes codes={dialog.codes} username={username} />
            <Button variant="ghost" onClick={() => setDialog(null)}>
              Done
            </Button>
          </div>
        )}
      </ResponsiveDialog>

      {/* Turn off */}
      <ResponsiveDialog
        open={dialog?.kind === "turn-off"}
        onOpenChange={(open) => !open && setDialog(null)}
        guardDirty={false}
        title="Turn off two-factor sign-in?"
        description="Signing in will only ask for your password or an emailed code, and your backup codes stop working."
      >
        <div className="flex justify-end gap-2">
          <Button variant="ghost" onClick={() => setDialog(null)}>
            Cancel
          </Button>
          <Button variant="destructive" disabled={deactivate.isPending} onClick={turnOff}>
            {deactivate.isPending && <Spinner data-icon="inline-start" />}
            Turn off
          </Button>
        </div>
      </ResponsiveDialog>
    </>
  );
};

export default TwoFactorSection;
