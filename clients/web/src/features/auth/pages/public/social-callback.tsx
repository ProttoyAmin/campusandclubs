import React from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import { Spinner } from "design/components/ui/spinner";
import { Button } from "design/components/ui/button";
import { paths } from "@/settings/routes";
import { useCountdown } from "@/shared/hooks/use-countdown";
import { applySession, useProviderLoginMutation } from "../../mutations";
import { authentication } from "../../services/authentication";
import { nextStepFor } from "../../lib/next-step";
import { errorMessage } from "../../components/otp/otp-verification";
import type { ProviderCallbackState } from "../../hooks/use-google-sign-in";

const REDIRECT_SECONDS = 3;

const REDIRECT_ERRORS: Record<string, string> = {
  email_taken: "An account already uses this email. Sign in with your password first, then connect Google in settings.",
  access_denied: "Google sign in was cancelled.",
  cancelled: "Google sign in was cancelled.",
  signup_closed: "Sign up is currently closed.",
};

/**
 * Finishes a provider sign in, then shows a short countdown before moving on.
 *
 * - Popup flow (default): the Google button navigates here with a one-time
 *   `code` in router state; it is posted to `provider/login/` once.
 * - Redirect flow (allauth): Google sends the browser back here; the session
 *   is already set, so we just read it.
 */
const SocialAuthCallback = () => {
  const location = useLocation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const providerLogin = useProviderLoginMutation();
  const [target, setTarget] = React.useState<string | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const started = React.useRef(false);

  React.useEffect(() => {
    if (started.current) return; // StrictMode runs effects twice; a code works once.
    started.current = true;

    const handoff = location.state as ProviderCallbackState | null;
    // Drop the code from history so back/reload can't replay it.
    if (handoff?.code) navigate(location.pathname, { replace: true, state: null });

    if (handoff?.code) {
      providerLogin.mutate(
        { provider: handoff.provider, code: handoff.code },
        {
          onSuccess: (session) => {
            const next = nextStepFor(session.data, handoff.from);
            // A username is still needed: go straight there, no countdown.
            if (session.data.pending_signup) navigate(next, { replace: true });
            else setTarget(next);
          },
          onError: (err) => setError(errorMessage(err)),
        },
      );
      return;
    }

    const redirectError = new URLSearchParams(location.search).get("error");
    if (redirectError) {
      setError(REDIRECT_ERRORS[redirectError] ?? "Something went wrong with Google sign in. Please try again.");
      return;
    }

    authentication.check_session().then((session) => {
      applySession(queryClient, session);
      if (session.data.authenticated || session.data.pending_signup || session.data.pending_stage) {
        setTarget(nextStepFor(session.data));
      } else {
        setError("We couldn't confirm your sign in. Please try again.");
      }
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center p-6 text-center space-y-4">
        <div role="alert" className="text-destructive font-medium">{error}</div>
        <Button
          variant="glass"
          className="rounded-full"
          onClick={() => navigate(paths.public.auth.signIn, { replace: true })}
        >
          Back to sign in
        </Button>
      </div>
    );
  }

  if (target) return <RedirectCountdown to={target} />;

  return (
    <div className="flex flex-col items-center justify-center p-10 space-y-4">
      <Spinner className="size-6" />
      <p className="text-sm text-muted-foreground">Signing you in...</p>
    </div>
  );
};

function RedirectCountdown({ to }: { to: string }) {
  const navigate = useNavigate();
  const [until] = React.useState(() => Date.now() + REDIRECT_SECONDS * 1000);
  const left = useCountdown(until);

  React.useEffect(() => {
    if (left === 0) navigate(to, { replace: true });
  }, [left, navigate, to]);

  return (
    <div className="flex flex-col items-center justify-center p-10 space-y-4 text-center">
      <p className="font-medium">You're signed in.</p>
      <p className="text-sm text-muted-foreground">Taking you there in {left}...</p>
      <Button variant="ghost" className="rounded-full" onClick={() => navigate(to, { replace: true })}>
        Continue now
      </Button>
    </div>
  );
}

export default SocialAuthCallback;
