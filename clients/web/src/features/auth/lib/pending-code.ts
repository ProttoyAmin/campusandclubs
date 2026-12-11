/**
 * What the code page needs to know about a code that was just emailed.
 *
 * Kept in sessionStorage (this tab only, cleared when it closes) so a reload
 * or a back/forward on the code page keeps working, instead of depending on
 * router `location.state`. The code itself is never stored, only timings and
 * the address it went to. The real source of truth is still the server
 * session: the code page checks it when nothing is stored here.
 */
import type { CodeIssued } from "../types";

export type CodeFlow = "verify-email" | "reset-password" | "login-code";

export const CODE_FLOWS: readonly CodeFlow[] = ["verify-email", "reset-password", "login-code"];

export const isCodeFlow = (value: unknown): value is CodeFlow =>
  typeof value === "string" && (CODE_FLOWS as readonly string[]).includes(value);

/** Seconds before "Resend" appears. The server still enforces its own limits. */
export const RESEND_COOLDOWN_SECONDS = 60;

export type PendingCode = {
  flow: CodeFlow;
  email?: string;
  /** Epoch ms when the code stops working, if the server said. */
  expiresAt: number | null;
  /** Epoch ms when resending is allowed. */
  resendAt: number;
  resendsLeft: number | null;
  maxAttempts: number | null;
  /** Where to go once the flow signs the user in. */
  redirectTo?: string;
};

const storageKey = (flow: CodeFlow) => `campusandclubs:pending-code:${flow}`;
const canStore = () => typeof window !== "undefined" && typeof sessionStorage !== "undefined";

/** Timings for a freshly issued code, from the server's answer. */
export function timingsFrom(issued: Partial<CodeIssued> | undefined, now = Date.now()) {
  const expiresIn = issued?.code_expires_in ?? null;
  const cooldown = expiresIn ? Math.min(RESEND_COOLDOWN_SECONDS, expiresIn) : RESEND_COOLDOWN_SECONDS;
  return {
    expiresAt: expiresIn ? now + expiresIn * 1000 : null,
    resendAt: now + cooldown * 1000,
    resendsLeft: issued?.resends_left ?? null,
  };
}

export function savePendingCode(
  flow: CodeFlow,
  issued?: Partial<CodeIssued>,
  extra: { email?: string; redirectTo?: string } = {},
): PendingCode {
  const entry: PendingCode = {
    flow,
    ...timingsFrom(issued),
    maxAttempts: issued?.max_attempts ?? null,
    ...extra,
  };
  if (canStore()) sessionStorage.setItem(storageKey(flow), JSON.stringify(entry));
  return entry;
}

export function readPendingCode(flow: CodeFlow): PendingCode | null {
  if (!canStore()) return null;
  try {
    const raw = sessionStorage.getItem(storageKey(flow));
    return raw ? (JSON.parse(raw) as PendingCode) : null;
  } catch {
    return null;
  }
}

/** After a resend: new expiry and cooldown, same email and redirect. */
export function refreshPendingCode(flow: CodeFlow, issued?: Partial<CodeIssued>): PendingCode | null {
  const current = readPendingCode(flow);
  if (!current) return null;
  const next = { ...current, ...timingsFrom(issued) };
  if (canStore()) sessionStorage.setItem(storageKey(flow), JSON.stringify(next));
  return next;
}

export function clearPendingCode(flow: CodeFlow) {
  if (canStore()) sessionStorage.removeItem(storageKey(flow));
}
