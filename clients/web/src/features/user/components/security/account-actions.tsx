import React from "react";
import { useNavigate } from "react-router-dom";
import { Button } from "design/components/ui/button";
import { Field, FieldDescription, FieldGroup, FieldLabel } from "design/components/ui/field";
import { Input } from "design/components/ui/input";
import { Spinner } from "design/components/ui/spinner";
import { toast } from "design/components/ui/toast";
import ResponsiveDialog from "@/shared/components/responsive-dialog";
import { paths } from "@/settings/routes";
import { useSession } from "@/features/auth/hooks";
import { errorMessage } from "@/features/auth/components/otp/otp-verification";
import { useDeactivateAccountMutation, useDeleteAccountMutation } from "../../mutations/settings";
import { useReauthentication } from "./reauthentication";

/**
 * Disable (hide the profile, sign out everywhere; signing in again turns it
 * back on) and delete (permanent) on Password & Security.
 *
 * Both ask for the password. Accounts that only sign in with Google confirm
 * with a recent sign-in instead (the reauthentication dialog).
 */
const AccountActions = () => {
  const { data: session } = useSession();
  const user = session?.data.user;
  const hasPassword = user?.has_usable_password ?? true;
  const navigate = useNavigate();
  const reauth = useReauthentication();

  const [open, setOpen] = React.useState<"disable" | "delete" | null>(null);
  const [password, setPassword] = React.useState("");
  const [confirm, setConfirm] = React.useState("");

  const deactivate = useDeactivateAccountMutation();
  const remove = useDeleteAccountMutation();
  const mutation = open === "delete" ? remove : deactivate;

  const close = () => {
    setOpen(null);
    setPassword("");
    setConfirm("");
    deactivate.reset();
    remove.reset();
  };

  const done = (message: string) => {
    close();
    toast.add({ type: "success", description: message });
    navigate(paths.public.auth.signIn, { replace: true });
  };

  const submit = (e: React.SubmitEvent) => {
    e.preventDefault();
    const pw = hasPassword ? { password } : {};
    const action =
      open === "delete"
        ? () => remove.mutateAsync({ ...pw, confirm })
        : () => deactivate.mutateAsync(pw);
    reauth
      .run(action)
      .then((result) => {
        if (!result) return;
        done(open === "delete" ? "Your account was deleted." : "Your account is disabled. Sign in again to turn it back on.");
      })
      .catch(() => undefined); // shown in the dialog
  };

  const canSubmit =
    (!hasPassword || password.length > 0) &&
    (open !== "delete" || confirm.trim().toLowerCase() === (user?.username ?? "").toLowerCase());

  return (
    <>
      {reauth.dialog}

      <div className="flex gap-1 w-full justify-between items-center mb-6">
        <h2 className="text-md flex flex-col items-start">
          Disable your account
          <span className="text-sm text-muted-foreground">
            Hide your profile and sign out everywhere. Sign in again any time to turn it back on.
          </span>
        </h2>
        <Button variant="outline" size="lg" className="px-6 text-destructive" onClick={() => setOpen("disable")}>
          Disable
        </Button>
      </div>
      <div className="flex gap-1 w-full justify-between items-center">
        <h2 className="text-md flex flex-col items-start">
          Delete your account
          <span className="text-sm text-muted-foreground">
            Permanently delete your account, posts and messages. This can't be undone.
          </span>
        </h2>
        <Button variant="destructive" size="lg" className="px-6" onClick={() => setOpen("delete")}>
          Delete account
        </Button>
      </div>

      <ResponsiveDialog
        open={open !== null}
        onOpenChange={(next) => !next && close()}
        guardDirty={false}
        title={open === "delete" ? "Delete your account?" : "Disable your account?"}
        description={
          open === "delete"
            ? "Your profile, posts and messages are removed for good. Clubs you own must be handed over or deleted first."
            : "Your profile is hidden and every device is signed out. Signing in again turns it back on."
        }
      >
        <form onSubmit={submit}>
          <FieldGroup>
            {hasPassword && (
              <Field>
                <FieldLabel htmlFor="account-action-password">Password</FieldLabel>
                <Input
                  id="account-action-password"
                  type="password"
                  autoComplete="current-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
              </Field>
            )}
            {open === "delete" && (
              <Field>
                <FieldLabel htmlFor="account-action-confirm">
                  Type your username <span className="font-mono">{user?.username}</span> to confirm
                </FieldLabel>
                <Input
                  id="account-action-confirm"
                  autoComplete="off"
                  value={confirm}
                  onChange={(e) => setConfirm(e.target.value)}
                />
              </Field>
            )}
            {mutation.isError && (
              <FieldDescription role="alert" className="text-destructive">
                {errorMessage(mutation.error)}
              </FieldDescription>
            )}
            <div className="flex justify-end gap-2">
              <Button type="button" variant="ghost" onClick={close}>
                Cancel
              </Button>
              <Button type="submit" variant="destructive" disabled={!canSubmit || mutation.isPending}>
                {mutation.isPending && <Spinner data-icon="inline-start" />}
                {open === "delete" ? "Delete account" : "Disable account"}
              </Button>
            </div>
          </FieldGroup>
        </form>
      </ResponsiveDialog>
    </>
  );
};

export default AccountActions;
