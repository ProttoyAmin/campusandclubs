import { useQuery } from "@tanstack/react-query";
import { sessionQueryOptions } from "../queries/session";
import {
  useLoginMutation,
  useLogoutMutation,
  useRequestPasswordResetMutation,
  useSignUpMutation,
  useSocialLoginMutation,
} from "../mutations";
import { useGoogleSignIn } from "./use-google-sign-in";

export { authKeys } from "../queries/keys";

/** The current session. `data` is always an `AppSession` once loaded. */
export const useSession = () => useQuery(sessionQueryOptions);

/** @deprecated Use the single-purpose hooks in `features/auth/mutations`. */
export const useAuth = () => ({
  login: useLoginMutation(),
  logout: useLogoutMutation(),
  signUp: useSignUpMutation(),
  forgotPassword: useRequestPasswordResetMutation(),
});

/** allauth full-page redirect sign in (fallback to the popup flow). */
export const useSocials = () => ({ socialLogin: useSocialLoginMutation() });

/** @deprecated Use `useGoogleSignIn`. */
export const useReactGoogleLogin = useGoogleSignIn;
