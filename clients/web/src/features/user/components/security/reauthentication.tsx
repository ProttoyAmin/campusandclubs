import React from "react";
import { useNavigate } from "react-router-dom";
import { Button } from "design/components/ui/button";
import { Field, FieldDescription, FieldGroup, FieldLabel } from "design/components/ui/field";
import { Input } from "design/components/ui/input";
import { Spinner } from "design/components/ui/spinner";
import ResponsiveDialog from "@/shared/components/responsive-dialog";
import type { AppError } from "@/settings/app/error";
import { paths } from "@/settings/routes";
import { useSession } from "@/features/auth/hooks";
import { useLogoutMutation, useReauthenticateMutation } from "@/features/auth/mutations";
import { errorMessage } from "@/features/auth/components/otp/otp-verification";
import { REAUTHENTICATION_REQUIRED, type ApiErrorBody } from "@/features/auth/types";

/** Did the API answer "confirm your password first"? */
export function isReauthenticationRequired(error: unknown): boolean {
  const body = (error as AppError<ApiErrorBody> | undefined)?.response?.data;
  return Boolean(body?.errors?.some((e) => e.code === REAUTHENTICATION_REQUIRED));
}

/**
 * Sensitive changes (two-factor, connecting accounts) need a recent sign-in.
 *
 *     const reauth = useReauthentication();
 *     reauth.run(() => mutation.mutateAsync(vars));
 *     ...
 *     {reauth.dialog}
 *
 * `run` calls the action; if the API answers `reauthentication_required` it
 * asks for the password, confirms it, then calls the action again. Any other
 * error is rethrown to the caller (and the mutation's own error state shows it).
 */
type Pending = {
  action: () => Promise<unknown>;
  resolve: (value: unknown) => void;
  reject: (error: unknown) => void;
};

export function useReauthentication() {
  const [pending, setPending] = React.useState<Pending | null>(null);

  /**
   * Resolves with the action's result, also when it only succeeded after the
   * password was confirmed. Resolves `undefined` if the user cancels.
   */
  const run = React.useCallback(async <T,>(action: () => Promise<T>): Promise<T | undefined> => {
    try {
      return await action();
    } catch (error) {
      if (!isReauthenticationRequired(error)) throw error;
      return new Promise<T | undefined>((resolve, reject) => {
        setPending({ action, resolve: resolve as (value: unknown) => void, reject });
      });
    }
  }, []);

  const dialog = (
    <ReauthenticateDialog
      open={pending !== null}
      onCancel={() => {
        pending?.resolve(undefined);
        setPending(null);
      }}
      onConfirmed={() => {
        if (!pending) return;
        setPending(null);
        pending.action().then(pending.resolve, pending.reject);
      }}
    />
  );

  return { run, dialog };
}

function ReauthenticateDialog({
  open,
  onCancel,
  onConfirmed,
}: {
  open: boolean;
  onCancel: () => void;
  onConfirmed: () => void;
}) {
  const { data: session } = useSession();
  const hasPassword = session?.data.user?.has_usable_password ?? true;
  const reauthenticate = useReauthenticateMutation();
  const logout = useLogoutMutation();
  const navigate = useNavigate();
  const [password, setPassword] = React.useState("");

  React.useEffect(() => {
    if (!open) {
      setPassword("");
      reauthenticate.reset();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open]);

  return (
    <ResponsiveDialog
      open={open}
      onOpenChange={(next) => !next && onCancel()}
      guardDirty={false}
      title="Confirm it's you"
      description={
        hasPassword
          ? "Enter your password to continue. You won't be asked again for a few minutes."
          : "Your account signs in with Google. Sign in again to confirm it's you, then try once more."
      }
    >
      {hasPassword ? (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            reauthenticate.mutate(password, { onSuccess: onConfirmed });
          }}
        >
          <FieldGroup>
            <Field data-invalid={reauthenticate.isError}>
              <FieldLabel htmlFor="reauth-password">Password</FieldLabel>
              <Input
                id="reauth-password"
                type="password"
                autoComplete="current-password"
                autoFocus
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
              {reauthenticate.isError && (
                <FieldDescription role="alert" className="text-destructive">
                  {errorMessage(reauthenticate.error)}
                </FieldDescription>
              )}
            </Field>
            <div className="flex justify-end gap-2">
              <Button type="button" variant="ghost" onClick={onCancel}>
                Cancel
              </Button>
              <Button type="submit" disabled={!password || reauthenticate.isPending}>
                {reauthenticate.isPending && <Spinner data-icon="inline-start" />}
                Confirm
              </Button>
            </div>
          </FieldGroup>
        </form>
      ) : (
        <div className="flex justify-end gap-2">
          <Button type="button" variant="ghost" onClick={onCancel}>
            Cancel
          </Button>
          <Button
            type="button"
            disabled={logout.isPending}
            onClick={() =>
              logout.mutate(undefined, {
                onSettled: () => navigate(paths.public.auth.signIn, { replace: true }),
              })
            }
          >
            Sign in again
          </Button>
        </div>
      )}
    </ResponsiveDialog>
  );
}
