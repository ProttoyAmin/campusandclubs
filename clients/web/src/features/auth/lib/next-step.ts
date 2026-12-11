import { paths } from "@/settings/routes";
import type { AuthState } from "../types";
import type { CodeFlow } from "./pending-code";
import { safeRedirect } from "./redirect";

/** The code flow a pending login stage needs, if any. */
export function codeFlowForStage(
  stage: AuthState["pending_stage"],
): CodeFlow | null {
  if (stage === "verify_email") return "verify-email";
  if (stage === "login_by_code") return "login-code";
  return null;
}

/**
 * Where an auth answer sends the user next. Every flow (password, code,
 * provider, reset) ends in an `AuthState`, so this is the one place that
 * decides between "you're in", "enter a code" and "pick a username".
 */
export function nextStepFor(state: AuthState, from?: string): string {
  if (state.authenticated) return safeRedirect(from);
  if (state.pending_signup) return paths.public.auth.providerSignup;
  if (state.pending_stage === "mfa_authenticate")
    return paths.public.auth.twoFactor;
  const flow = codeFlowForStage(state.pending_stage);
  if (flow) return paths.public.auth.verifyCode(flow);
  return paths.public.auth.signIn;
}
