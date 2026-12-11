import { Button } from "design/components/ui/button";
import { Spinner } from "design/components/ui/spinner";
import googleIconLogo from "../../../assets/google-icon-logo.svg";
import { useGoogleSignIn } from "../hooks/use-google-sign-in";
import { useSocialLoginMutation } from "../mutations";

/**
 * Which Google flow the button uses.
 *  - "popup":    Google's popup returns a one-time code, posted to our
 *                `provider/login/`; the callback page redirects. (default)
 *  - "redirect": allauth's full-page redirect (`socialLogin.mutate("google")`).
 */
export const GOOGLE_SIGN_IN_MODE: "popup" | "redirect" = "popup";

type Props = { disabled?: boolean; label?: string };

/** Google sign in in the app's own button style, for sign in and sign up. */
export function GoogleButton({ disabled, label = "Continue with Google" }: Props) {
  const google = useGoogleSignIn();
  const socialLogin = useSocialLoginMutation();
  const pending = GOOGLE_SIGN_IN_MODE === "popup" ? google.isPending : socialLogin.isPending;

  const start = () => {
    if (GOOGLE_SIGN_IN_MODE === "popup") google.start();
    else socialLogin.mutate("google");
  };

  return (
    <div className="flex flex-col gap-1 w-full">
      <Button
        type="button"
        variant="glass"
        className="rounded-full w-full"
        size="lg"
        disabled={disabled || pending}
        onClick={start}
      >
        {pending ? (
          <Spinner className="size-4" data-icon="inline-start" />
        ) : (
          <img src={googleIconLogo} alt="" className="mr-2" width={14} height={14} />
        )}
        {pending ? "Connecting to Google..." : label}
      </Button>
      {google.error && <p role="alert" className="text-destructive text-sm text-center">{google.error}</p>}
    </div>
  );
}
