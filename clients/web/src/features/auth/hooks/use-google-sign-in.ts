import { useCallback, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { useGoogleLogin } from "@react-oauth/google";
import { paths } from "@/settings/routes";
import { fromLocation } from "../lib/redirect";

/** State handed to the callback page, which finishes the sign in. */
export type ProviderCallbackState = {
  provider: "google";
  code: string;
  from?: string;
};

function randomState(): string {
  const bytes = new Uint8Array(16);
  crypto.getRandomValues(bytes);
  return Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
}

/**
 * Google sign in with our own button: opens Google's popup (auth-code flow),
 * then hands the one-time code to the callback page, which posts it to
 * `provider/login/` and redirects. No full page reload.
 *
 * A random `state` is sent with the request and must come back unchanged, so
 * a code injected from another window is rejected.
 */
export function useGoogleSignIn() {
  const navigate = useNavigate();
  const location = useLocation();
  const [error, setError] = useState<string | null>(null);
  const [isPending, setIsPending] = useState(false);
  // Fixed for this mount: the Google client is created once with it.
  const [expectedState] = useState(() => (typeof crypto !== "undefined" ? randomState() : ""));

  const login = useGoogleLogin({
    flow: "auth-code",
    // Must match the backend's code exchange (redirect_uri="postmessage").
    ux_mode: "popup",
    state: expectedState,
    onSuccess: (response) => {
      setIsPending(false);
      if (!response.code || response.state !== expectedState) {
        setError("Google sign in could not be verified. Please try again.");
        return;
      }
      const state: ProviderCallbackState = {
        provider: "google",
        code: response.code,
        from: fromLocation(location.state),
      };
      navigate(paths.public.auth.socialCallback, { state, replace: true });
    },
    onError: () => {
      setIsPending(false);
      setError("Google sign in failed. Please try again.");
    },
    onNonOAuthError: () => {
      // Popup closed or blocked.
      setIsPending(false);
    },
  });

  const start = useCallback(() => {
    setError(null);
    setIsPending(true);
    login();
  }, [login]);

  return { start, isPending, error };
}
